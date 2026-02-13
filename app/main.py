from fastapi import FastAPI
from sqlalchemy import create_engine, Column, Integer, String, text
from pydantic import Field


from fastapi import Body # Without this fastapi expects in query parameter and not in json body. If we want email in json body and not in query params, then this
# needs to be done

from app.db.session import engine
from app.models.base import Base

# Fast API App
app = FastAPI()

from app.routers.user_router import user_router
from app.routers.post_router import post_router
from app.routers.comment_router import comment_router

app.include_router(user_router, prefix="/users", tags=["Users"])
app.include_router(post_router, prefix="/posts", tags=["posts"])
app.include_router(comment_router, prefix="/comments", tags=["comments"])



@app.on_event("startup")
def startup():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("Database connected")
    except Exception as e:
        print("Database connection failed", e)

    Base.metadata.create_all(bind=engine)
    print("Tables created/ensured")

#Simple endpoints
@app.get("/")
def root():
    return {"message": "Hello World"}












































# from fastapi import FastAPI
# from app.db.session import engine
# from sqlalchemy import text
# import app.models.user 
# from app.db.base import Base

# app = FastAPI()

# @app.get("/")
# def root(): 
#     return {"message": "Hello World"}

# @app.on_event("startup")
# def startup():
#     try:
#         with engine.connect() as conn:
#             conn.execute(text("SELECT 1"))
#         print("Database connected ✅")
#     except Exception as e:
#         print("Database connection failed ❌", e)


#     Base.metadata.create_all(bind=engine)
#     print("Tables created/ensured ✅")


# # app/
# # │
# # ├── main.py              # App entry point
# # ├── core/                # App-wide config & security
# # │   ├── config.py
# # │   ├── security.py
# # │   └── settings.py
# # │
# # ├── db/                  # Database setup
# # │   ├── base.py
# # │   ├── session.py
# # │   └── init_db.py
# # │
# # ├── models/              # ORM models
# # │   ├── user.py
# # │   ├── post.py
# # │   └── comment.py
# # │
# # ├── schemas/             # Pydantic schemas
# # │   ├── user.py
# # │   ├── post.py
# # │   └── comment.py
# # │
# # ├── crud/                # Database logic
# # │   ├── user.py
# # │   ├── post.py
# # │   └── comment.py
# # │
# # ├── api/                 # Routes
# # │   ├── deps.py          # Dependencies
# # │   └── v1/
# # │       ├── api.py       # Router registry
# # │       └── endpoints/
# # │           ├── users.py
# # │           ├── posts.py
# # │           └── comments.py
# # │
# # ├── services/            # Business logic (optional)
# # │   └── auth.py
# # │
# # └── tests/
# #     └── test_users.py
