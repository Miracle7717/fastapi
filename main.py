from typing import Protocol

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class Book(BaseModel):
    id: int
    title: str
    author: str
    published_year: int
    genre: str


class ErrorResponse(BaseModel):
    detail: str


class BookRepository(Protocol):
    def list_books(self) -> list[Book]: ...

    def get_book(self, book_id: int) -> Book | None: ...


class InMemoryBookRepository:
    def __init__(self) -> None:
        self._books = [
            Book(
                id=1,
                title="Мастер и Маргарита",
                author="Михаил Булгаков",
                published_year=1967,
                genre="Роман",
            ),
            Book(
                id=2,
                title="Преступление и наказание",
                author="Фёдор Достоевский",
                published_year=1866,
                genre="Роман",
            ),
            Book(
                id=3,
                title="Война и мир",
                author="Лев Толстой",
                published_year=1869,
                genre="Эпопея",
            ),
        ]

    def list_books(self) -> list[Book]:
        return self._books

    def get_book(self, book_id: int) -> Book | None:
        return next((book for book in self._books if book.id == book_id), None)


class CatalogUpstreamError(Exception):
    """Raised when the catalog's upstream data source is unavailable."""


repository = InMemoryBookRepository()
app = FastAPI(
    title="Книжный каталог",
    description="API для просмотра списка книг и карточки книги.",
    version="1.0.0",
)


def get_repository() -> BookRepository:
    return repository


@app.exception_handler(HTTPException)
async def handle_http_error(_, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


@app.exception_handler(CatalogUpstreamError)
async def handle_upstream_error(_, __: CatalogUpstreamError) -> JSONResponse:
    return JSONResponse(
        status_code=502,
        content={"detail": "Источник каталога временно недоступен"},
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(_, __: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера"},
    )


@app.get(
    "/books",
    response_model=list[Book],
    summary="Получить список книг",
    responses={502: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Книги"],
)
def list_books(
    book_repository: BookRepository = Depends(get_repository),
) -> list[Book]:
    return book_repository.list_books()


@app.get(
    "/books/{book_id}",
    response_model=Book,
    summary="Получить книгу по ID",
    responses={
        404: {"model": ErrorResponse},
        422: {"description": "Некорректный формат ID"},
        502: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    tags=["Книги"],
)
def get_book(
    book_id: int,
    book_repository: BookRepository = Depends(get_repository),
) -> Book:
    book = book_repository.get_book(book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Книга не найдена")
    return book
