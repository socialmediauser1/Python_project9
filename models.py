from datetime import date

from sqlalchemy import Boolean, Column, Date, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

book_authors = Table(
    "book_authors",
    Base.metadata,
    Column("book_id", ForeignKey("books.book_id"), primary_key=True),
    Column("author_id", ForeignKey("authors.author_id"), primary_key=True),
    Column("role", String(30), nullable=False, default="author"),
)


class Publisher(Base):
    __tablename__ = "publishers"

    id: Mapped[int] = mapped_column("publisher_id", Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    country: Mapped[str | None] = mapped_column(String(80))
    archived: Mapped[bool] = mapped_column(Boolean, default=False)

    books: Mapped[list["Book"]] = relationship(
        back_populates="publisher", cascade="all, delete-orphan"
    )


class Author(Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column("author_id", Integer, primary_key=True)
    first_name: Mapped[str] = mapped_column(String(60), nullable=False)
    last_name: Mapped[str] = mapped_column(String(60), nullable=False)
    birth_date: Mapped[date | None]
    email: Mapped[str | None] = mapped_column(String(120), unique=True)

    books: Mapped[list["Book"]] = relationship(
        secondary=book_authors, back_populates="authors"
    )
    profile: Mapped["AuthorProfile"] = relationship(
        back_populates="author", cascade="all, delete-orphan", uselist=False
    )


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column("book_id", Integer, primary_key=True)
    publisher_id: Mapped[int] = mapped_column(
        ForeignKey("publishers.publisher_id"), nullable=False
    )
    isbn: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    availability_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="available", server_default="available"
    )

    publisher: Mapped["Publisher"] = relationship(back_populates="books")
    authors: Mapped[list["Author"]] = relationship(
        secondary=book_authors, back_populates="books"
    )
    detail: Mapped["BookDetail"] = relationship(
        back_populates="book", cascade="all, delete-orphan", uselist=False
    )


class BookDetail(Base):
    __tablename__ = "book_details"

    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.book_id"), primary_key=True, unique=True
    )
    pages: Mapped[int | None]
    language: Mapped[str | None] = mapped_column(String(40))
    publication_year: Mapped[int | None] = mapped_column("pub_year", Integer)

    book: Mapped["Book"] = relationship(back_populates="detail", uselist=False)


class AuthorProfile(Base):
    __tablename__ = "author_profiles"

    author_id: Mapped[int] = mapped_column(
        ForeignKey("authors.author_id"), primary_key=True, unique=True
    )
    bio: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(String(200))
    joined_date: Mapped[date | None] = mapped_column(Date)

    author: Mapped["Author"] = relationship(back_populates="profile", uselist=False)
