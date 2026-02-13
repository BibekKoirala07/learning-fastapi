from fastapi import APIRouter, Depends, Header,status, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.dependencies.auth_guard import current_user, JWTPayload
from app.dependencies.db import get_db

from app.schemas.user import PydanticUser
from app.schemas.post import PydanticPost

from app.models.post import ModelPost
from app.models.user import ModelUser

post_router = APIRouter()

class GetAllPostsForUserResponse(BaseModel):
    message: str
    data: list[PydanticPost]

@post_router.get("/for_user", response_model=GetAllPostsForUserResponse)
def get_all_posts_for_yourself(db: Session = Depends(get_db), current_user: JWTPayload = Depends(current_user)) -> GetAllPostsForUserResponse:
    user_id = current_user.sub
    print("current", current_user)
    existing = db.query(ModelUser).filter(ModelUser.id == user_id).first()
    if not existing:
        raise HTTPException(detail="No such user exists", status_code=status.HTTP_403_FORBIDDEN)
    all_posts = db.query(ModelPost).filter(ModelPost.user_id == existing.id).all()
    response_posts = [PydanticPost.model_validate(post) for post in all_posts]
    return GetAllPostsForUserResponse(message="All posts fetched for user", data=response_posts)


class GetPostResponse(BaseModel):
    message: str
    data: PydanticPost

@post_router.get("/{post_id}", response_model=GetPostResponse)
def get_post(post_id: int, db: Session = Depends(get_db), current_user: JWTPayload = Depends(current_user)):
    post = db.query(ModelPost).filter(ModelPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    # Optionally: make sure only the owner or admin can fetch
    if str(post.user_id) != current_user.sub:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to view this post")
    return GetPostResponse(message="Post fetched successfully", data=PydanticPost.model_validate(post))

class PostCreateRequest(BaseModel):
    title: str
    description: str

class PostCreateResponse(BaseModel):
    message: str
    data: PydanticPost

@post_router.post("/create", response_model=PostCreateResponse)
def create_posts(data: PostCreateRequest, db: Session = Depends(get_db), current_user: JWTPayload= Depends(current_user)) -> PostCreateResponse:
    user_id = current_user.sub
    existing = db.query(ModelUser).filter(ModelUser.id == user_id).first()
    if not existing:
        raise HTTPException(detail="No such user exists", status_code=status.HTTP_403_FORBIDDEN)
    
    to_be_pushed_posts = ModelPost(user_id= existing.id, title=data.title, description= data.description)
    db.add(to_be_pushed_posts)
    db.commit()
    db.refresh(to_be_pushed_posts)
    response_posts = PydanticPost.model_validate(to_be_pushed_posts)
    return PostCreateResponse(message="Post created successfully", data=response_posts)

class PostUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None

class PostUpdateResponse(BaseModel):
    message: str
    data: PydanticPost

@post_router.put("/{post_id}", response_model=PostUpdateResponse)
def update_post(
    post_id: int,
    data: PostUpdateRequest,
    db: Session = Depends(get_db),
    current_user: JWTPayload = Depends(current_user)
) -> PostUpdateResponse:
    print("post_id", post_id)
    post = db.query(ModelPost).filter(ModelPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    if str(post.user_id) != str(current_user.sub):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to update this post")
    
    updated_fields = data.model_dump(exclude_unset=True)
    for field, value in updated_fields.items():
        setattr(post, field, value)

    db.commit()
    db.refresh(post)
    return PostUpdateResponse(message="Post updated successfully", data=PydanticPost.model_validate(post))


class DeletePostResponse(BaseModel):
    message: str

@post_router.delete("/{post_id}", response_model=DeletePostResponse)
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: JWTPayload = Depends(current_user)
) -> DeletePostResponse:
    post = db.query(ModelPost).filter(ModelPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    if str(post.user_id) != current_user.sub:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to delete this post")
    
    db.delete(post)
    db.commit()
    return DeletePostResponse(message="Post deleted successfully")

