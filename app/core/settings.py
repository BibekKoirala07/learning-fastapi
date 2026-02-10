from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
import os

DB_URI="postgresql://ebpearls:ebpearls@localhost:5432/demo"

DOTENV = os.path.join(os.path.dirname(__file__), ".env")

class Settings(BaseSettings):
    db_uri: str = Field(validation_alias="DB_URI")

    # Use SettingsConfigDict for better type hinting and IDE support
    model_config = SettingsConfigDict(env_file=DOTENV)



# settings = Settings()
# print(settings.db_uri)

