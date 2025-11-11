from typing import List

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from database import Base, engine, get_db
from models import Author, Book, BookDetail, Publisher
from schemas import (
    AuthorStats,
    BookCreate,
    BookOut,
    BookUpdate,
    PublisherAveragePages,
    PublisherCreate,
    PublisherOut,
    PublisherUpdate,
    PublisherBookCount,
)

app = FastAPI(title="Library API")

Base.metadata.create_all(bind=engine)


def _publisher_query(db: Session):
    return db.query(Publisher).options(selectinload(Publisher.books))


def _book_query(db: Session):
    return db.query(Book).options(
        selectinload(Book.publisher),
        selectinload(Book.authors),
        selectinload(Book.detail),
    )


def _trim_archived_books(publisher: Publisher) -> None:
    if publisher.books:
        publisher.books[:] = [book for book in publisher.books if not book.archived]


def _get_active_publisher(db: Session, publisher_id: int) -> Publisher:
    publisher = (
        _publisher_query(db)
        .filter(Publisher.id == publisher_id)
        .first()
    )
    if not publisher or publisher.archived:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publisher not found")
    _trim_archived_books(publisher)
    return publisher


def _get_active_book(db: Session, book_id: int) -> Book:
    book = (
        _book_query(db)
        .filter(Book.id == book_id)
        .first()
    )
    if not book or book.archived:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")
    return book


def _load_authors(db: Session, author_ids: List[int]) -> List[Author]:
    unique_ids = list(dict.fromkeys(author_ids))
    if not unique_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one author must be provided.",
        )
    authors = db.query(Author).filter(Author.id.in_(unique_ids)).all()
    if len(authors) != len(unique_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more author IDs are invalid.",
        )
    return authors


@app.post("/publishers", response_model=PublisherOut, status_code=status.HTTP_201_CREATED)
def create_publisher(payload: PublisherCreate, db: Session = Depends(get_db)):
    publisher = Publisher(**payload.dict())
    db.add(publisher)
    db.flush()
    db.refresh(publisher)
    return _get_active_publisher(db, publisher.id)


@app.get("/publishers", response_model=List[PublisherOut])
def list_publishers(db: Session = Depends(get_db)):
    publishers = (
        _publisher_query(db)
        .filter(Publisher.archived.is_(False))
        .all()
    )
    for publisher in publishers:
        _trim_archived_books(publisher)
    return publishers


@app.get("/publishers/{publisher_id}", response_model=PublisherOut)
def get_publisher(publisher_id: int, db: Session = Depends(get_db)):
    return _get_active_publisher(db, publisher_id)


@app.put("/publishers/{publisher_id}", response_model=PublisherOut)
def update_publisher(
    publisher_id: int, payload: PublisherUpdate, db: Session = Depends(get_db)
):
    publisher = _get_active_publisher(db, publisher_id)
    update_data = payload.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(publisher, field, value)
    db.add(publisher)
    db.flush()
    db.refresh(publisher)
    return _get_active_publisher(db, publisher.id)


@app.delete("/publishers/{publisher_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_publisher(publisher_id: int, db: Session = Depends(get_db)):
    publisher = _get_active_publisher(db, publisher_id)
    publisher.archived = True
    db.add(publisher)


@app.post("/books", response_model=BookOut, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, db: Session = Depends(get_db)):
    publisher = db.query(Publisher).filter(Publisher.id == payload.publisher_id).first()
    if not publisher or publisher.archived:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid publisher.")
    authors = _load_authors(db, payload.author_ids)

    book = Book(
        title=payload.title,
        isbn=payload.isbn,
        publisher_id=payload.publisher_id,
        authors=authors,
    )
    if payload.detail:
        book.detail = BookDetail(**payload.detail.dict())
    db.add(book)
    db.flush()
    db.refresh(book)
    return _get_active_book(db, book.id)


@app.get("/books", response_model=List[BookOut])
def list_books(db: Session = Depends(get_db)):
    return (
        _book_query(db)
        .filter(Book.archived.is_(False))
        .all()
    )


@app.get("/books/by-author/{author_id}", response_model=List[BookOut])
def books_by_author(author_id: int, db: Session = Depends(get_db)):
    stmt = (
        select(Book)
        .options(
            selectinload(Book.publisher),
            selectinload(Book.authors),
            selectinload(Book.detail),
        )
        .join(Book.authors)
        .filter(Author.id == author_id)
        .filter(Book.archived.is_(False))
    )
    return db.scalars(stmt).all()


@app.get("/books/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: Session = Depends(get_db)):
    return _get_active_book(db, book_id)


@app.put("/books/{book_id}", response_model=BookOut)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db)):
    book = _get_active_book(db, book_id)
    update_data = payload.dict(exclude_unset=True)

    if "publisher_id" in update_data:
        publisher = db.query(Publisher).filter(Publisher.id == update_data["publisher_id"]).first()
        if not publisher or publisher.archived:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid publisher.")
        book.publisher_id = update_data["publisher_id"]

    if "author_ids" in update_data:
        author_ids = update_data["author_ids"]
        if author_ids is None or len(author_ids) == 0:
            book.authors = []
        else:
            book.authors = _load_authors(db, author_ids)

    if "detail" in update_data:
        detail_payload = update_data["detail"]
        if detail_payload is None:
            if book.detail:
                book.detail = None
        else:
            detail_data = detail_payload
            if book.detail:
                for field, value in detail_data.items():
                    setattr(book.detail, field, value)
            else:
                book.detail = BookDetail(**detail_data)

    for field in ("title", "isbn"):
        if field in update_data and update_data[field] is not None:
            setattr(book, field, update_data[field])

    db.add(book)
    db.flush()
    db.refresh(book)
    return _get_active_book(db, book.id)


@app.delete("/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, db: Session = Depends(get_db)):
    book = _get_active_book(db, book_id)
    book.archived = True
    db.add(book)


@app.get("/authors/stats", response_model=List[AuthorStats])
def author_stats(
    min_books: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    stmt = (
        select(
            Author.id.label("author_id"),
            Author.first_name,
            Author.last_name,
            func.count(Book.id).label("book_count"),
        )
        .join(Author.books)
        .filter(Book.archived.is_(False))
        .group_by(Author.id, Author.first_name, Author.last_name)
        .having(func.count(Book.id) > min_books)
    )
    rows = db.execute(stmt).all()
    return [
        AuthorStats(
            author_id=row.author_id,
            first_name=row.first_name,
            last_name=row.last_name,
            book_count=row.book_count,
        )
        for row in rows
    ]


@app.get("/publishers/avg-pages", response_model=List[PublisherAveragePages])
def publishers_average_pages(db: Session = Depends(get_db)):
    stmt = (
        select(
            Publisher.id.label("publisher_id"),
            Publisher.name,
            func.avg(BookDetail.pages).label("average_pages"),
        )
        .join(Publisher.books)
        .outerjoin(BookDetail, BookDetail.book_id == Book.id)
        .filter(Publisher.archived.is_(False))
        .filter(Book.archived.is_(False))
        .group_by(Publisher.id, Publisher.name)
    )
    rows = db.execute(stmt).all()
    return [
        PublisherAveragePages(
            publisher_id=row.publisher_id,
            name=row.name,
            average_pages=row.average_pages,
        )
        for row in rows
    ]


@app.get("/publishers/with-many-books", response_model=List[PublisherOut])
def publishers_with_many_books(
    min_books: int = Query(1, ge=1), db: Session = Depends(get_db)
):
    stmt = (
        select(Publisher)
        .options(selectinload(Publisher.books))
        .join(Publisher.books)
        .filter(Publisher.archived.is_(False))
        .filter(Book.archived.is_(False))
        .group_by(Publisher.id)
        .having(func.count(Book.id) > min_books)
    )
    publishers = db.scalars(stmt).all()
    for publisher in publishers:
        _trim_archived_books(publisher)
    return publishers


@app.get("/publishers/book-counts", response_model=List[PublisherBookCount])
def publisher_book_counts(db: Session = Depends(get_db)):
    stmt = (
        select(Publisher)
        .options(selectinload(Publisher.books))
        .filter(Publisher.archived.is_(False))
    )
    publishers = db.scalars(stmt).all()
    counts: List[PublisherBookCount] = []
    for publisher in publishers:
        active_books = [book for book in publisher.books if not book.archived]
        counts.append(
            PublisherBookCount(
                publisher_id=publisher.id,
                name=publisher.name,
                book_count=len(active_books),
            )
        )
    return counts
