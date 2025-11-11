"""
Utility script that demonstrates query optimization patterns for:
1. Avoiding N+1 lookups with selectinload()
2. Projecting only needed columns
3. Applying filters at the SQL layer
4. Using pagination with limit/offset

Run via: `python query_best_practices.py`
Make sure the database has seed data first (see seed_data.py).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload, load_only

from database import SessionLocal, engine
from models import Author, Book, Publisher

engine.echo = True


def demonstrate_n_plus_one(session) -> None:
    print("\n--- Task 1: Avoid N+1 with selectinload() ---")
    stmt = (
        select(Publisher)
        .options(selectinload(Publisher.books).load_only(Book.id, Book.title, Book.archived))
        .filter(Publisher.archived.is_(False))
        .order_by(Publisher.name)
    )
    publishers = session.scalars(stmt).all()
    for publisher in publishers:
        active_books = [book for book in publisher.books if not book.archived]
        print(f"{publisher.name} -> {len(active_books)} active books")


def demonstrate_over_fetching(session) -> None:
    print("\n--- Task 2: Project only needed Author columns ---")
    stmt = (
        select(Author.id, Author.first_name, Author.last_name)
        .order_by(Author.first_name, Author.last_name)
    )
    for author_id, first_name, last_name in session.execute(stmt):
        print(f"Author {author_id}: {first_name} {last_name}")


def demonstrate_sql_filtering(session) -> None:
    print("\n--- Task 3: Filter in SQL instead of Python ---")
    all_books = session.scalars(select(Book)).all()
    python_filtered = [book for book in all_books if book.availability_status == "available"]
    print(f"[Inefficient] Python filtered {len(python_filtered)} available books out of {len(all_books)}")

    optimized_stmt = (
        select(Book)
        .where(Book.availability_status == "available")
        .order_by(Book.title)
    )
    sql_filtered = session.scalars(optimized_stmt).all()
    print(f"[Optimized] SQL returned {len(sql_filtered)} available books directly")


def demonstrate_pagination(session, page_size: int = 5, page_number: int = 1) -> None:
    print("\n--- Task 4: Paginate book results ---")
    offset = (page_number - 1) * page_size
    paginated_stmt = (
        select(Book)
        .options(load_only(Book.id, Book.title))
        .order_by(Book.id)
        .limit(page_size)
        .offset(offset)
    )
    books = session.scalars(paginated_stmt).all()
    print(f"Page {page_number} (size {page_size}) contains {len(books)} books:")
    for book in books:
        print(f"  Book #{book.id}: {book.title}")


def main() -> None:
    session = SessionLocal()
    try:
        demonstrate_n_plus_one(session)
        demonstrate_over_fetching(session)
        demonstrate_sql_filtering(session)
        demonstrate_pagination(session, page_size=5, page_number=1)
    finally:
        session.close()


if __name__ == "__main__":
    main()
