from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# from app.core.settings import settings
# from app.core.settings import DB_URI

DB_URI = "postgresql://ebpearls:ebpearls@localhost:5432/demo"
# engine = create_engine(DB_URI, pool_pre_ping=True)
# SessionLocal = sessionmaker(bind=engine, autoflush=True, autocommit=False)

engine = create_engine(DB_URI, pool_pre_ping=True)

sessionLocal = sessionmaker(autoflush=True,autocommit=False,bind=engine)