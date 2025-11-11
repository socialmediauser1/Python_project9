from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker


DATABASE_URL="sqlite:///C:/Users/malta/OneDrive/Рабочий стол/dbeaver/project9/project9db"

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)

Base = declarative_base()


def ensure_soft_delete_columns() -> None:
    """Add archived columns to publishers/books tables if they are missing."""
    with engine.begin() as connection:
        for table_name in ("publishers", "books"):
            result = connection.execute(text(f"PRAGMA table_info({table_name})"))
            column_names = {row[1] for row in result}
            if "archived" not in column_names:
                connection.execute(
                    text(f"ALTER TABLE {table_name} ADD COLUMN archived INTEGER DEFAULT 0")
                )

ensure_soft_delete_columns()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
