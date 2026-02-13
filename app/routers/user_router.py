from fastapi import APIRouter, Depends, Header, HTTPException, status
from jose import jwt
from sqlalchemy.orm import Session
from typing import List
from pydantic import EmailStr, BaseModel
from app.models.user import ModelUser, UserRole
from app.schemas.user import PydanticUser
from datetime import timedelta, datetime
import bcrypt
from sqlalchemy.orm import joinedload
from app.db.session import sessionLocal as SessionLocal
from app.dependencies.db import get_db
from app.dependencies.auth_guard import current_user, JWTPayload

SECRET_KEY = "your_secret_key_here"  # use env var in real apps
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # 1 hour

user_router = APIRouter()

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(plain_password: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain_password.encode(), hashed.encode())


class UserInGetAllUsersResponse(BaseModel):
    message: str
    data: List[PydanticUser]


@user_router.get("/")
def list_users(db: Session = Depends(get_db), current_user: JWTPayload = Depends(current_user)):
    print("current_user", current_user)
    users = db.query(ModelUser).all()
    # users_list = [PydanticUser(email=str(user.email), id=str(user.id), role=role=UserRole(user.role), username =str( user.username)) for user in users]
    users_list = [PydanticUser.model_validate(user) for user in users]
    return UserInGetAllUsersResponse(message="Users fetched successfully", data=users_list)


class getMeResponse(BaseModel):
    message: str
    data: PydanticUser

@user_router.get("/me", response_model=getMeResponse)
def get_me(db: Session = Depends(get_db), current_user:JWTPayload = Depends(current_user)) -> getMeResponse:
    print("seb in current_user", current_user.sub)
    user = db.query(ModelUser).options(joinedload(ModelUser.posts)).filter(ModelUser.id == int(current_user.sub)).first()
    if not user:
        raise HTTPException(detail="User not found, YOu probably stole the access token",status_code=status.HTTP_401_UNAUTHORIZED)
    response_user = PydanticUser.model_validate(user)
    return getMeResponse(message="You are fetched successfully", data=response_user)


@user_router.get("/{user_id}")
def get_user(user_id: int, db: Session = Depends(get_db)):
    # db: Session = SessionLocal() # it is new database session. It is like unit of work. This is manual session management of db. 
    user = db.query(ModelUser).filter(ModelUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="No such user found")
    return getMeResponse(data=PydanticUser.model_validate(user), message="User fetched successfully")

class UserRegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.USER
    

class UserRegisterResponse(BaseModel):
    message: str
    data: PydanticUser

@user_router.post("/register", response_model=UserRegisterResponse, status_code=201, tags=["Authentication"])
# in normal python typing just means type hinting, but in fastapi, it is enforced. It is done so by pydantic
# def register(email: str = Body(...), password: str = Body(...)): # ... means required
def register(user_register_request: UserRegisterRequest, db: Session = Depends(get_db)) -> UserRegisterResponse:
    # db: Session = SessionLocal() # single transaction scope 
    print("email and password", user_register_request)
    # email, password =  user_register_request.values()
    existing = db.query(ModelUser).filter(ModelUser.email == user_register_request.email).first()
    print("existing", existing)
    if(existing):
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed_pw = hash_password(user_register_request.password)
    user = ModelUser(email=user_register_request.email, username=user_register_request.username, hashed_password=hashed_pw, role=user_register_request.role)
    db.add(user)
    db.commit()
    db.refresh(user) # just updates the inmemory user object with db values like id,created and other things
    response_user_data = PydanticUser.from_orm(user) # automatically convert sql object to UserData which we intend to send in data field
    return UserRegisterResponse(
        message="User registered successfully",
        data=response_user_data
    )

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserLoginResponse(BaseModel):
    message: str
    data: PydanticUser
    accessToken: str

@user_router.post("/login", response_model=UserLoginResponse, status_code=200, tags=["Authentication"], summary="Login a user", deprecated=False) # response_model is for output validation. helps serializing(means converting sqlalchemy object to the format that can be sent to network. )
def login(user: UserLoginRequest,db: Session = Depends(get_db)) -> UserLoginResponse: # But you can add it but it is just compile time type checking
    existing: ModelUser | None = db.query(ModelUser).filter(ModelUser.email == user.email).first()
    if existing is None:
        raise HTTPException(detail="No such user exists", status_code=404)
    if not verify_password(plain_password=user.password, hashed=str(existing.hashed_password)):
        raise HTTPException(status_code=401, detail="Wrong password")
    payload = {
        "sub": str(existing.id),
        "email": str(existing.email),
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }
    access_token = jwt.encode(payload, SECRET_KEY, ALGORITHM)

    response_data = PydanticUser.model_validate(existing) # This just means it will map existing (ORM object) to pydantic model instance which is UserData
    return UserLoginResponse(message="User Logged in successfully",accessToken=access_token, data=response_data)  

class UserUpdateRequest(BaseModel):
    email: EmailStr | None = None
    username: str | None = None
    role: UserRole | None = None


class UserUpdateResponse(BaseModel):
    message: str
    data: PydanticUser

@user_router.put("/{user_id}", response_model=UserUpdateResponse)
def update_user(
        user_id: int,
        data: UserUpdateRequest,
        current_user: JWTPayload = Depends(current_user),
        db: Session = Depends(get_db)
        # authorization: str = Header(...)
        # email: str = Body(...)
    ) -> UserUpdateResponse:
        if user_id != int(current_user.sub):
            raise HTTPException(status_code=404, detail="params and toekn id don't match")
        user = db.query(ModelUser).filter(ModelUser.id == current_user.sub).first()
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
        return UserUpdateResponse(message="User updated successfully", data=PydanticUser.from_orm(user))


@user_router.delete("/{user_id}")
def delete_user(user_id: int, db:Session = Depends(get_db), current_user: JWTPayload = Depends(current_user)):
    if user_id != int(current_user.sub):
        raise HTTPException(status_code=404, detail="params and toekn id don't match")
    user = db.query(ModelUser).filter(ModelUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="NO such user exists")
    db.delete(user)
    db.commit()
    return {"message": f"The user with id {user_id} is deleted successfully"}