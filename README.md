# Книжный каталог API

Небольшое REST API на FastAPI для чтения каталога книг. Данные хранятся в
памяти процесса.

## Запуск

```powershell
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Откройте интерактивную документацию Swagger UI: <http://127.0.0.1:8000/docs>.
Скриншот Swagger UI:

![Swagger UI с маршрутами LIST и DETAIL](docs/swagger-ui.png)

## Маршруты

| Метод | Путь | Результат |
|---|---|---|
| `GET` | `/books` | Список книг (LIST), `200` |
| `GET` | `/books/{book_id}` | Одна книга (DETAIL), `200` |

Пример успешного ответа `GET /books/1`:

```json
{
  "id": 1,
  "title": "Мастер и Маргарита",
  "author": "Михаил Булгаков",
  "published_year": 1967,
  "genre": "Роман"
}
```

## Ошибки

Ошибки API возвращаются в JSON с полем `detail`. Некорректный тип `book_id`
обрабатывает валидация FastAPI и возвращает `422`.

| HTTP-код | Условие | Пример ответа |
|---|---|---|
| `404` | Книга с таким ID отсутствует | `{"detail":"Книга не найдена"}` |
| `422` | ID не является целым числом | Ответ валидации FastAPI |
| `502` | Недоступен источник данных каталога | `{"detail":"Источник каталога временно недоступен"}` |
| `500` | Неожиданная внутренняя ошибка | `{"detail":"Внутренняя ошибка сервера"}` |

Ответ `500` не раскрывает текст внутреннего исключения.

## Тестирование

Позитивные и негативные проверки, включая ошибки `404`, `422`, `502` и `500`,
реализованы с помощью `pytest` и `fastapi.testclient.TestClient`. Для фиксации
результатов используется библиотека `pytest-html`.

Запустить все тесты:

```powershell
python -m pytest -v --html=docs/test-report.html --self-contained-html
```

Подробный HTML-отчёт последнего запуска: [docs/test-report.html](docs/test-report.html).

| Тест | Тип | Ожидаемый результат |
|---|---|---|
| `test_list_books_returns_seeded_books` | Позитивный | `GET /books` возвращает список из 3 книг (`200`) |
| `test_detail_returns_requested_book` | Позитивный | `GET /books/2` возвращает книгу с ID 2 (`200`) |
| `test_detail_returns_404_for_unknown_book` | Негативный | Неизвестный ID возвращает JSON-ошибку (`404`) |
| `test_detail_returns_422_for_non_integer_id` | Негативный | Строковый ID возвращает ошибку валидации (`422`) |
| `test_upstream_failure_returns_502` | Негативный | Сбой источника каталога преобразуется в безопасную ошибку (`502`) |
| `test_unexpected_repository_failure_returns_safe_500` | Негативный | Неожиданное исключение списка и карточки скрывается за ответом `500` |
