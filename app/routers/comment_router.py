from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List

from app.dependencies.auth_guard import current_user, JWTPayload
from app.dependencies.db import get_db

from app.models.comment import ModelComment
from app.models.user import ModelUser
from app.models.post import ModelPost

from app.schemas.comment import PydanticComment

comment_router = APIRouter()


# ----------------------------
# Responses
# ----------------------------
class CommentResponse(BaseModel):
    message: str
    data: PydanticComment


class GetCommentsForPostResponse(BaseModel):
    message: str
    data: List[PydanticComment]


class CommentCreateRequest(BaseModel):
    content: str


class CommentCreateResponse(BaseModel):
    message: str
    data: PydanticComment


class CommentUpdateRequest(BaseModel):
    content: str | None = None


class CommentUpdateResponse(BaseModel):
    message: str
    data: PydanticComment


class CommentDeleteResponse(BaseModel):
    message: str


# ----------------------------
# CRUD Routes
# ----------------------------

@comment_router.get("/for_post/{post_id}", response_model=GetCommentsForPostResponse)
def get_comments_for_post(post_id: int, db: Session = Depends(get_db)):
    existing_post = db.query(ModelPost).filter(ModelPost.id == post_id).first()
    if not existing_post:
        raise HTTPException(detail="No such post found", status_code=status.HTTP_409_CONFLICT)
    comments = db.query(ModelComment).filter(ModelComment.post_id == post_id).all()
    response = [PydanticComment.model_validate(c) for c in comments]
    return GetCommentsForPostResponse(message="Comments fetched for post", data=response)


@comment_router.post("/create/{post_id}", response_model=CommentCreateResponse)
def create_comment(post_id: int,data: CommentCreateRequest, db: Session = Depends(get_db), current_user: JWTPayload = Depends(current_user)):
    existing_post = db.query(ModelPost).filter(ModelPost.id == post_id).first()
    if not existing_post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    comment = ModelComment(user_id=current_user.sub, post_id=post_id, content=data.content)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentCreateResponse(message="Comment created successfully", data=PydanticComment.model_validate(comment))


@comment_router.put("/{comment_id}", response_model=CommentUpdateResponse)
def update_comment(comment_id: int, data: CommentUpdateRequest, db: Session = Depends(get_db), current_user: JWTPayload = Depends(current_user)):
    comment = db.query(ModelComment).filter(ModelComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if str(comment.user_id) != current_user.sub:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to update this comment")

    updated_fields = data.model_dump(exclude_unset=True)
    for field, value in updated_fields.items():
        setattr(comment, field, value)

    db.commit()
    db.refresh(comment)
    return CommentUpdateResponse(message="Comment updated successfully", data=PydanticComment.model_validate(comment))


@comment_router.delete("/{comment_id}", response_model=CommentDeleteResponse)
def delete_comment(comment_id: int, db: Session = Depends(get_db), current_user: JWTPayload = Depends(current_user)):
    comment = db.query(ModelComment).filter(ModelComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if str(comment.user_id) != str(current_user.sub):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to delete this comment")

    db.delete(comment)
    db.commit()
    return CommentDeleteResponse(message="Comment deleted successfully")
