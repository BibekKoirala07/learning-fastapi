from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# from app.core.settings import settings
from app.core.settings import DB_URI

engine = create_engine(DB_URI, pool_pre_ping=True)

sessionLocal = sessionmaker(autoflush=True,autocommit=True,bind=engine)