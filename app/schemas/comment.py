from pydantic import BaseModel

class PydanticComment(BaseModel):
    id: int
    content: str
    user_id: int
    post_id: int

    model_config = {
        "from_attributes": True
    }
