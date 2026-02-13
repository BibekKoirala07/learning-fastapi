from pydantic import BaseModel

class PydanticPost(BaseModel):
    id: int
    title: str
    description: str
    user_id: str | int

    model_config = {
        "from_attributes": True # necessary to convert the sql alchemy object to this object
    }


# class PostData(BaseModel):
#     id: int | str
#     title: str
#     description: str
#     # user: duplicateUserData

#     model_config = {
#         "from_attributes": True
#     }



