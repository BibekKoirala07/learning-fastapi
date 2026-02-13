from fastapi import Depends, Header, HTTPException, status
from app.routers.user_router import get_db
from jose import jwt, ExpiredSignatureError, JWTError
from sqlalchemy.orm import Session
from pydantic import BaseModel
# from typing import TypedDict
from datetime import datetime, timezone

SECRET_KEY = "your_secret_key_here"  # use env var in real apps
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # 1 hour

class JWTPayload(BaseModel): # We always need to inherit from base model otherwise pydantic doesn't work at all. 
    sub: str        # user id
    email: str
    exp: datetime


def current_user(db: Session = Depends(get_db), authorization: str = Header(...)) -> JWTPayload:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authorization missing")
    
    token = authorization.split(" ")[1]

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        print("payload", payload)
        if not payload:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Nothing in payload")
    
        response_payload = JWTPayload.model_validate(payload)
        return response_payload
    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Expired Signature")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Jwt error")
