from fastapi import FastAPI, HTTPException, status
from sqlalchemy import create_engine, Column, Integer, String, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session, relationship, joinedload
import enum
from sqlalchemy import Enum as SQLAEnum, ForeignKey
# import jwt
from jose import jwt, ExpiredSignatureError, JWTError
from datetime import datetime, timedelta
from fastapi import Header
from typing import List

from pydantic import Field

import bcrypt
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(plain_password: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain_password.encode(), hashed.encode())

from fastapi import Depends

from fastapi import Body # Without this fastapi expects in query parameter and not in json body. If we want email in json body and not in query params, then this
# needs to be done

from pydantic import BaseModel, EmailStr

class UserRole(str, enum.Enum):
    USER = "user"
    ADMIN = "admin"

class duplicateUserData(BaseModel):
    id: int | str
    username: str
    email: EmailStr
    role: UserRole = UserRole.USER

    model_config = {
        "from_attributes": True # necessary to convert the sql alchemy object to this object
    }

class PostData(BaseModel):
    id: int | str
    title: str
    description: str
    # user: duplicateUserData

    model_config = {
        "from_attributes": True
    }

class UserData(BaseModel):
    id: int | str
    username: str
    email: EmailStr
    role: UserRole = UserRole.USER
    posts: list[PostData] = Field(default_factory=list, alias="post")  # While learning there was some naming conflict with this and I wrote post instead of posts(which was in ormm model). but we canuse 
    # post and use this field to make it work

    model_config = {
        "from_attributes": True, # necessary to convert the sql alchemy object to this object
        "populate_by_name": True,
    }


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserLoginResponse(BaseModel):
    message: str
    data: UserData
    accessToken: str

class UserRegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.USER
    

class UserRegisterResponse(BaseModel):
    message: str
    data: UserData

DB_URI = "postgresql://ebpearls:ebpearls@localhost:5432/demo"
engine = create_engine(DB_URI, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=True, autocommit=False)

# Base and Models
class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SQLAEnum(UserRole), default=UserRole.USER, nullable=False)

    # lazy laoded by default 
    posts = relationship("Post", back_populates="user") # lists are heavier and sql alchemy will wait until the user do users.posts before lazy loading them. 


class Post(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True)
    title = Column(String(55), unique=True, nullable=False)
    description = Column(String(55), nullable=False)
    likesCount = Column(Integer, default=0)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False) # foreign key

    # Optional: create a relationship so you can access the user from post
    user = relationship("User", back_populates="posts") # It tells that whenever it fetches the post object from DB, populate the full User object that matches this post. 
    # db.refresh() and db.refresh relaod the row from the DB including all ther relationship which is user. that is why we get user object automatically while fetching the post
    # and the point of confusionis is user.posts loaded ? Well no, normally loading happens when we do user.posts. It happens at that point rather than at the beginning but since 
    # the post is one to one with user, loading that user already is faster than going again and doing it while posts.user. but at both case lazy loaded by default

# Fast API App
app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except:
        db.rollback()
        raise
    finally:
        db.close()

@app.on_event("startup")
def startup():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("Database connected")
    except Exception as e:
        print("Database connection failed", e)

    Base.metadata.create_all(bind=engine)
    print("Tables created/ensured")

#Simple endpoints
@app.get("/")
def root():
    return {"message": "Hello World"}

@app.post("/users/register", response_model=UserRegisterResponse, status_code=201, tags=["Authentication"])
# in normal python typing just means type hinting, but in fastapi, it is enforced. It is done so by pydantic
# def register(email: str = Body(...), password: str = Body(...)): # ... means required
def register(user_register_request: UserRegisterRequest, db: Session = Depends(get_db)) -> UserRegisterResponse:
    # db: Session = SessionLocal() # single transaction scope 
    print("email and password", user_register_request)
    # email, password =  user_register_request.values()
    existing = db.query(User).filter(User.email == user_register_request.email).first()
    print("existing", existing)
    if(existing):
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed_pw = hash_password(user_register_request.password)
    user = User(email=user_register_request.email, username=user_register_request.username, hashed_password=hashed_pw, role=user_register_request.role)
    db.add(user)
    db.commit()
    db.refresh(user) # just updates the inmemory user object with db values like id,created and other things
    response_user_data = UserData.from_orm(user) # automatically convert sql object to UserData which we intend to send in data field
    return UserRegisterResponse(
        message="User registered successfully",
        data=response_user_data
    )

SECRET_KEY = "your_secret_key_here"  # use env var in real apps
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # 1 hour

@app.post("/users/login", response_model=UserLoginResponse, status_code=200, tags=["Authentication"], summary="Login a user", deprecated=False) # response_model is for output validation. helps serializing(means converting sqlalchemy object to the format that can be sent to network. )
def login(user: UserLoginRequest,db: Session = Depends(get_db)) -> UserLoginResponse: # But you can add it but it is just compile time type checking
    print("user in UserLoginRequest", user)
    existing: User | None = db.query(User).filter(User.email == user.email).first()
    if existing is None:
        raise HTTPException(detail="No such user exists", status_code=404)
    # if str(existing.hashed_password) != user.password:
    if not verify_password(plain_password=user.password, hashed=str(existing.hashed_password)):
        raise HTTPException(status_code=401, detail="Wrong password")
    
    payload = {
        "sub": str(existing.id),
        "email": str(existing.email),
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }

    access_token = jwt.encode(payload, SECRET_KEY, ALGORITHM)

    response_data = UserData.model_validate(existing) # This just means it will map existing (ORM object) to pydantic model instance which is UserData
    return UserLoginResponse(message="User Logged in successfully",accessToken=access_token, data=response_data)  


class UserInGetAllUsers(BaseModel):
    id: str
    username: str
    email: EmailStr
    role: str

class UserInGetAllUsersResponse(BaseModel):
    message: str
    data: List[UserInGetAllUsers]

@app.get("/users")
def list_users(db: Session = Depends(get_db), authorization: str = Header(...)):
    if not authorization.startswith("Bearer"):
        raise HTTPException(detail="Wrong kind of token", status_code=status.HTTP_401_UNAUTHORIZED)
    
    try:
        token = authorization.split(" ")[1] # we get bearer token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        print("payload in users", payload)
        if payload is None:
            return {"message": "Invalid token"}
    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="the token has expired")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Something was wrong with Jwt")

    users = db.query(User).all()
    users_list = [UserInGetAllUsers(email=str(user.email), id=str(user.id), role=str(user.role), username =str( user.username)) for user in users]
    return UserInGetAllUsersResponse(message="Users fetched successfully", data=users_list)


class getMeResponse(BaseModel):
    message: str
    data: UserData

@app.get("/users/me", response_model=getMeResponse)
def get_me(db: Session = Depends(get_db) ,authorization: str = Header(...)) -> getMeResponse:
    print("authorization in get me", authorization)
    if not authorization.startswith("Bearer"):
        raise HTTPException(detail="it doesn't start with bearer",status_code=status.HTTP_401_UNAUTHORIZED)
    
    try:
        token: str = authorization.split(" ")[1]
        payload = jwt.decode(token,SECRET_KEY, algorithms=[ALGORITHM])
        print("the payload is this", payload)
        if payload is None:
            raise HTTPException(detail="Something went wrong with payload", status_code=status.HTTP_401_UNAUTHORIZED)
        
        user = db.query(User).options(joinedload(User.posts)).filter(User.id == payload["sub"]).first()
        if not user:
            raise HTTPException(detail="User not found, YOu probably stole the access  token",status_code=status.HTTP_401_UNAUTHORIZED)
        response_user = UserData.from_orm(user)
        return getMeResponse(message="You are fetched successfully", data=response_user)

    except ExpiredSignatureError:
        raise HTTPException(detail="Your accessToken has expired", status_code=status.HTTP_401_UNAUTHORIZED)
    except JWTError:
        raise HTTPException(detail="Something went wrong with JWT", status_code=status.HTTP_401_UNAUTHORIZED)
    


@app.get("/users/{user_id}")
def get_user(user_id: int):
    db: Session = SessionLocal() # it is new database session. It is like unit of work. This is manual session management of db. 
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=400, detail="No such user found")
        return getMeResponse(data=UserData.from_orm(user), message="User fetched successfully")
    finally:
        db.close()

@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="NO such user exists")
        db.delete(user)
        db.commit()
        return {"message": f"The user with id {user_id} is deleted successfully"}
    finally:
        db.close()

class UserUpdateRequest(BaseModel):
    email: EmailStr | None = None
    username: str | None = None
    role: UserRole | None = None

class UserUpdateResponse(BaseModel):
    message: str
    data: UserData

@app.put("/users/{user_id}", response_model=UserUpdateResponse)
def update_user(
        user_id: int,
        data: UserUpdateRequest,
        authorization: str = Header(...)
        # email: str = Body(...)
    ) -> UserUpdateResponse:
    db: Session = SessionLocal()
    try:
        token = authorization.split(" ")[1]
        payload = jwt.decode(token,SECRET_KEY, algorithms=[ALGORITHM])
        print("the payload is this", payload)
        if payload is None:
            raise HTTPException(detail="Something went wrong with payload", status_code=status.HTTP_401_UNAUTHORIZED)
        
        print("data in userUpdaterequest", data)
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="No such user found")
        
        included_data = data.model_dump(exclude_unset=True)

        print("after flushing None", included_data)
        for field, value in included_data.items():
            setattr(user, field, value)

        # user.email = email # type: ignore

        # Save to DB
        db.commit()

        # Refresh from DB
        db.refresh(user)

        return UserUpdateResponse(message="User updated successfully", data=UserData.from_orm(user))
    finally:
        db.close()

class PostCreateRequest(BaseModel):
    title: str
    description: str

class PostCreateResponse(BaseModel):
    message: str
    data: PostData

@app.post("/posts/create", response_model=PostCreateResponse)
def create_posts(data: PostCreateRequest, db: Session = Depends(get_db),authorization: str = Header(...)) -> PostCreateResponse:
    
    if not authorization:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No Authorization")
    
    try:
        token = authorization.split(" ")[1]
        payload = jwt.decode(token,SECRET_KEY, algorithms=[ALGORITHM])
        print("the payload is this", payload)
        if payload is None:
            raise HTTPException(detail="Something went wrong with payload", status_code=status.HTTP_401_UNAUTHORIZED)
        
        user_id = payload["sub"]
        existing = db.query(User).filter(User.id == user_id).first()
        if not existing:
            raise HTTPException(detail="No such user exists", status_code=status.HTTP_403_FORBIDDEN)
        
        to_be_pushed_posts = Post(user_id= existing.id, title=data.title, description= data.description)

        db.add(to_be_pushed_posts)
        db.commit()
        db.refresh(to_be_pushed_posts)

        response_posts = PostData.model_validate(to_be_pushed_posts)
        return PostCreateResponse(message="Post created successfully", data=response_posts)


    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="JWT expired")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Something went wrong with jwt")
































# from fastapi import FastAPI
# from app.db.session import engine
# from sqlalchemy import text
# import app.models.user 
# from app.db.base import Base

# app = FastAPI()

# @app.get("/")
# def root(): 
#     return {"message": "Hello World"}

# @app.on_event("startup")
# def startup():
#     try:
#         with engine.connect() as conn:
#             conn.execute(text("SELECT 1"))
#         print("Database connected ✅")
#     except Exception as e:
#         print("Database connection failed ❌", e)


#     Base.metadata.create_all(bind=engine)
#     print("Tables created/ensured ✅")


# # app/
# # │
# # ├── main.py              # App entry point
# # ├── core/                # App-wide config & security
# # │   ├── config.py
# # │   ├── security.py
# # │   └── settings.py
# # │
# # ├── db/                  # Database setup
# # │   ├── base.py
# # │   ├── session.py
# # │   └── init_db.py
# # │
# # ├── models/              # ORM models
# # │   ├── user.py
# # │   ├── post.py
# # │   └── comment.py
# # │
# # ├── schemas/             # Pydantic schemas
# # │   ├── user.py
# # │   ├── post.py
# # │   └── comment.py
# # │
# # ├── crud/                # Database logic
# # │   ├── user.py
# # │   ├── post.py
# # │   └── comment.py
# # │
# # ├── api/                 # Routes
# # │   ├── deps.py          # Dependencies
# # │   └── v1/
# # │       ├── api.py       # Router registry
# # │       └── endpoints/
# # │           ├── users.py
# # │           ├── posts.py
# # │           └── comments.py
# # │
# # ├── services/            # Business logic (optional)
# # │   └── auth.py
# # │
# # └── tests/
# #     └── test_users.py
