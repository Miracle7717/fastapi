import pytest
from fastapi.testclient import TestClient

from main import CatalogUpstreamError, app, get_repository


class FailingRepository:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def list_books(self):
        raise self.error

    def get_book(self, book_id: int):
        raise self.error


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_list_books_returns_seeded_books(client):
    response = client.get("/books")

    assert response.status_code == 200
    assert len(response.json()) == 3
    assert response.json()[0] == {
        "id": 1,
        "title": "Мастер и Маргарита",
        "author": "Михаил Булгаков",
        "published_year": 1967,
        "genre": "Роман",
    }


def test_detail_returns_requested_book(client):
    response = client.get("/books/2")

    assert response.status_code == 200
    assert response.json()["id"] == 2
    assert response.json()["title"] == "Преступление и наказание"


def test_detail_returns_404_for_unknown_book(client):
    response = client.get("/books/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Книга не найдена"}


def test_detail_returns_422_for_non_integer_id(client):
    response = client.get("/books/not-an-id")

    assert response.status_code == 422


def test_upstream_failure_returns_502(client):
    app.dependency_overrides[get_repository] = lambda: FailingRepository(
        CatalogUpstreamError()
    )

    response = client.get("/books")

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Источник каталога временно недоступен"
    }


@pytest.mark.parametrize("path", ["/books", "/books/1"])
def test_unexpected_repository_failure_returns_safe_500(client, path):
    app.dependency_overrides[get_repository] = lambda: FailingRepository(
        RuntimeError("sensitive internal detail")
    )
    internal_error_client = TestClient(app, raise_server_exceptions=False)

    response = internal_error_client.get(path)

    assert response.status_code == 500
    assert response.json() == {"detail": "Внутренняя ошибка сервера"}
    assert "sensitive internal detail" not in response.text
