from app.db.session import engine
from app.db.base import Base
import app.models.user

def init_db():
    # You must import your models BEFORE calling Base.metadata.create_all().
    # Why? Because Base.metadata only knows about tables for models that have already been defined in Python. 
    Base.metadata.create_all(bind=engine)
    print("All the table has been created")

if __name__ == "__main__":
    init_db()