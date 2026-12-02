from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

sqlite_file_name = "./database.sqlite"

engine = create_engine(
    "sqlite:///" + sqlite_file_name,
    connect_args={"check_same_thread": False}
)

Session = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
