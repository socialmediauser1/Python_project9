from __future__ import annotations

from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict


class PublisherBase(BaseModel):
    name: str
    country: Optional[str] = None


class PublisherCreate(PublisherBase):
    pass


class PublisherUpdate(BaseModel):
    name: Optional[str] = None
    country: Optional[str] = None


class PublisherSummary(PublisherBase):
    id: int
    archived: bool = False

    model_config = ConfigDict(from_attributes=True)


class BookDetailBase(BaseModel):
    pages: Optional[int] = None
    language: Optional[str] = None
    publication_year: Optional[int] = None


class BookDetailCreate(BookDetailBase):
    pass


class BookDetailOut(BookDetailBase):
    book_id: int

    model_config = ConfigDict(from_attributes=True)


class AuthorBase(BaseModel):
    first_name: str
    last_name: str
    birth_date: Optional[date] = None


class AuthorCreate(AuthorBase):
    pass


class AuthorOut(AuthorBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class BookBase(BaseModel):
    title: str
    isbn: str


class BookCreate(BookBase):
    publisher_id: int
    author_ids: List[int]
    detail: Optional[BookDetailCreate] = None


class BookUpdate(BaseModel):
    title: Optional[str] = None
    isbn: Optional[str] = None
    publisher_id: Optional[int] = None
    author_ids: Optional[List[int]] = None
    detail: Optional[BookDetailCreate] = None


class BookSummary(BookBase):
    id: int
    publisher_id: int
    archived: bool = False

    model_config = ConfigDict(from_attributes=True)


class BookOut(BookSummary):
    publisher: PublisherSummary
    authors: List[AuthorOut]
    detail: Optional[BookDetailOut] = None


class PublisherOut(PublisherSummary):
    books: List[BookSummary] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class AuthorStats(BaseModel):
    author_id: int
    first_name: str
    last_name: str
    book_count: int


class PublisherAveragePages(BaseModel):
    publisher_id: int
    name: str
    average_pages: Optional[float] = None


class PublisherBookCount(BaseModel):
    publisher_id: int
    name: str
    book_count: int
