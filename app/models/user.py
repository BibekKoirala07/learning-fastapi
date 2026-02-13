from app.models.base import Base
from sqlalchemy import Column, Integer, String, Enum
from sqlalchemy.orm import relationship
import enum
from app.models.post import ModelPost

class UserRole(str, enum.Enum):
    USER = "user"
    ADMIN = "admin"


class ModelUser(Base):
    __tablename__ = "users"
    id = Column(Integer,primary_key=True)
    username = Column(String(55), nullable=False)
    email = Column(String(55), nullable=False, unique=True)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)

    # lazy loaded by default
    posts = relationship("ModelPost", back_populates="user")
    comments = relationship("ModelComment", back_populates="user")
