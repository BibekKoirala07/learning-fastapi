from app.models.base import Base
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

class ModelPost(Base):
    __tablename__ = "posts"
    id = Column(Integer, nullable=False, primary_key=True)
    title = Column(String(55), nullable=False)
    description = Column(String(55), nullable=False)
    user_id = Column(Integer,ForeignKey("users.id"), nullable=False )
    likes_count = Column("likesCount",Integer, default=0)

    user = relationship("ModelUser", back_populates="posts")
    comments = relationship("ModelComment", back_populates="post") 


    # class Post(Base):
    # __tablename__ = "posts"
    # id = Column(Integer, primary_key=True)
    # title = Column(String(55), unique=True, nullable=False)
    # description = Column(String(55), nullable=False)
    # likesCount = Column(Integer, default=0)
    # user_id = Column(Integer, ForeignKey("users.id"), nullable=False) # foreign key

    # # Optional: create a relationship so you can access the user from post
    # user = relationship("User", back_populates="posts") # It tells that whenever it fetches the post object from DB, populate the full User object that matches this post. 
    # # db.refresh() and db.refresh relaod the row from the DB including all ther relationship which is user. that is why we get user object automatically while fetching the post
    # # and the point of confusionis is user.posts loaded ? Well no, normally loading happens when we do user.posts. It happens at that point rather than at the beginning but since 
    # # the post is one to one with user, loading that user already is faster than going again and doing it while posts.user. but at both case lazy loaded by default
