from pydantic import EmailStr, BaseModel
from app.models.user import UserRole

class PydanticUser(BaseModel):
    id: int | str
    username: str
    email: EmailStr
    role: UserRole = UserRole.USER

    model_config = {
        "from_attributes": True
    }

# class UserData(BaseModel):
#     id: int | str
#     username: str
#     email: EmailStr
#     role: UserRole = UserRole.USER
#     posts: list[PostData] = Field(default_factory=list, alias="post")  # While learning there was some naming conflict with this and I wrote post instead of posts(which was in ormm model). but we canuse 
#     # post and use this field to make it work

#     model_config = {
#         "from_attributes": True, # necessary to convert the sql alchemy object to this object
#         "populate_by_name": True,
#     }





