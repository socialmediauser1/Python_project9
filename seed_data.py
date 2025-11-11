from __future__ import annotations

import argparse
from typing import Dict

from faker import Faker
from sqlalchemy import select, func

from database import SessionLocal
from models import Author, AuthorProfile, Book, BookDetail, Publisher


BASE_FAKER_SEED = 424242

AVAILABILITY_CHOICES = ("available", "checked_out", "reserved")


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Value must be a positive integer.")
    return number


def build_faker(seed_offset: int) -> Faker:
    faker = Faker()
    faker.seed_instance(BASE_FAKER_SEED + seed_offset)
    return faker


def get_or_create_publisher(
    session,
    cache: Dict[str, Publisher],
    name: str,
    country_factory,
    id_allocator,
) -> tuple[Publisher, bool]:
    if name in cache:
        return cache[name], False

    stmt = select(Publisher).where(Publisher.name == name)
    publisher = session.execute(stmt).scalar_one_or_none()
    created = False
    if publisher is None:
        publisher = Publisher(
            id=id_allocator(),
            name=name,
            country=country_factory(),
        )
        session.add(publisher)
        session.flush()
        created = True
    cache[name] = publisher
    return publisher, created


def seed_database(author_count: int, books_per_author: int) -> dict[str, int]:
    session = SessionLocal()
    created = {"authors": 0, "books": 0, "publishers": 0}
    publisher_cache: Dict[str, Publisher] = {}

    try:
        with session.begin():
            next_ids = {
                "author": int(session.execute(select(func.max(Author.id))).scalar_one() or 0),
                "publisher": int(session.execute(select(func.max(Publisher.id))).scalar_one() or 0),
                "book": int(session.execute(select(func.max(Book.id))).scalar_one() or 0),
            }

            def allocate_id(key: str) -> int:
                next_ids[key] += 1
                return next_ids[key]

            for idx in range(author_count):
                iteration_faker = build_faker(idx)
                first_name = iteration_faker.first_name()
                last_name = iteration_faker.last_name()
                email = f"{first_name}.{last_name}.{idx}@library.local".lower()

                stmt = select(Author).where(Author.email == email)
                author = session.execute(stmt).scalar_one_or_none()
                if author:
                    continue

                author = Author(
                    id=allocate_id("author"),
                    first_name=first_name,
                    last_name=last_name,
                    birth_date=iteration_faker.date_of_birth(minimum_age=25, maximum_age=80),
                    email=email,
                )
                author.profile = AuthorProfile(
                    bio=iteration_faker.paragraph(nb_sentences=3),
                    website=f"https://{iteration_faker.domain_name()}",
                    joined_date=iteration_faker.date_between(
                        start_date="-10y", end_date="today"
                    ),
                )
                session.add(author)
                session.flush()
                created["authors"] += 1

                for book_idx in range(books_per_author):
                    publisher_name = iteration_faker.company()
                    publisher, was_created = get_or_create_publisher(
                        session,
                        publisher_cache,
                        publisher_name,
                        country_factory=lambda f=iteration_faker: f.country(),
                        id_allocator=lambda: allocate_id("publisher"),
                    )
                    if was_created:
                        created["publishers"] += 1

                    book = Book(
                        id=allocate_id("book"),
                        title=iteration_faker.sentence(nb_words=5).rstrip("."),
                        isbn=iteration_faker.isbn13(separator="-"),
                        publisher_id=publisher.id,
                        availability_status=iteration_faker.random_element(
                            AVAILABILITY_CHOICES
                        ),
                    )
                    book.authors.append(author)
                    book.detail = BookDetail(
                        pages=iteration_faker.random_int(min=120, max=900),
                        language=iteration_faker.language_name(),
                        publication_year=iteration_faker.random_int(
                            min=1980, max=2024
                        ),
                    )
                    session.add(book)
                    created["books"] += 1
    finally:
        session.close()

    return created


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed the database with authors and their books."
    )
    parser.add_argument(
        "--authors",
        type=positive_int,
        default=10,
        help="Number of authors (users) to create.",
    )
    parser.add_argument(
        "--books-per-author",
        type=positive_int,
        default=3,
        help="Number of books (child records) to create for each author.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    results = seed_database(args.authors, args.books_per_author)
    print(
        f"Seed complete. Added {results['authors']} authors, "
        f"{results['books']} books, and {results['publishers']} publishers."
    )


if __name__ == "__main__":
    main()
