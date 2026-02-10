from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, Column, Integer, String, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session
import enum
from sqlalchemy import Enum as SQLAEnum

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

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserLoginResponse(BaseModel):
    id: int
    email: EmailStr

    class Config:
        orm_mode = True # necessary if you return sql alchemy object directly

class UserRegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.USER

class UserRegisterResponse(BaseModel):
    id: int
    email: EmailStr
    role: UserRole

    class Config: 
        orm_mode = True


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
    user = User(email=user_register_request.email, hashed_password=hashed_pw, role=user_register_request.role)
    db.add(user)
    db.commit()
    db.refresh(user) # just updates the inmemory user object with db values like id,created and other things
    return UserRegisterResponse.from_orm(user) # automatically convert sql object to UserRegisterResponse


@app.post("/users/login", response_model=UserLoginResponse, status_code=200, tags=["Authentication"], summary="Login a user", deprecated=False) # response_model is for output validation. helps serializing(means converting sqlalchemy object to the format that can be sent to network. )
def login(user: UserLoginRequest,db: Session = Depends(get_db)) -> UserLoginResponse: # But you can add it but it is just compile time type checking
    print("user in UserLoginRequest", user)
    existing: User | None = db.query(User).filter(User.email == user.email).first()
    if existing is None:
        raise HTTPException(detail="No such user exists", status_code=404)
    if str(existing.hashed_password) != user.password:
        raise HTTPException(status_code=401, detail="Wrong password")
    return UserLoginResponse.from_orm(existing) # This just means it will map existing (ORM object) to pydantic model instance. 

@app.get("/users")
def list_users(db: Session = Depends(get_db)):
    try:
        users = db.query(User).all()
        return [{ "id": u.id, "email": u.email } for u in users ]
    finally:
        db.close()

@app.get("/users/{user_id}")
def get_user(user_id: int):
    db: Session = SessionLocal() # it is new database session. It is like unit of work. This is manual session management of db. 
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=400, detail="No such user found")
        return {"id": user.id, "email": user.email}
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

@app.put("/users/{user_id}")
def update_user(user_id: int, email: str = Body(...)):
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="No such user found")
        
        user.email = email # type: ignore

        # Save to DB
        db.commit()

        # Refresh from DB
        db.refresh(user)

        return {
            "id": user.id,
            "email": user.email
        }
    finally:
        db.close()

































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
