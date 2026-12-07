# ПР6 — бронирование переговорных комнат

Индивидуальный вариант №1. Python 3.12, FastAPI, SQLite, pytest.

Работа выполняется по TDD (Red → Green → Refactor).

## Установка и запуск

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn booking.main:create_application --factory
```

Swagger UI: http://127.0.0.1:8000/docs. БД по умолчанию `booking.sqlite3`, путь можно задать переменной `BOOKING_DB`. При запуске доступны комнаты `r1` и `r2`.

## Публичный API

| Метод | Путь | Результат |
|---|---|---|
| POST | `/bookings` | 201, новая бронь ACTIVE |
| GET | `/bookings/{booking_id}` | 200, бронь |
| GET | `/rooms/{room_id}/bookings` | 200, список включая отменённые |
| POST | `/bookings/{booking_id}/cancel` | 200, бронь CANCELLED |

Создание: JSON с `room_id`, `user_id`, `start`, `end` (ISO 8601, локальное время Москвы без смещения). Отмена: JSON с `user_id`. Это учебный API, идентификатор пользователя передаётся явно; полноценная авторизация вне рамок задачи. Границы интервалов полуоткрытые `[start, end)`. Отмена возможна строго до начала.

Notification Service представлен интерфейсом `send_booking_created(user_id=..., booking_id=..., room_id=..., start=..., end=...)` и локальной заглушкой, которая пишет в журнал. Реальные сообщения не отправляются. Отдельная спецификация интерфейса преподавателя не предоставлена; поля и типы согласованы на основе текста варианта.

## Тестирование

```bash
python -m pytest -v
python -m pytest --cov=booking --cov-report=term-missing
python -m pytest tests/test_unit.py
python -m pytest tests/test_api.py
python -m pytest tests/test_contract.py
python -m pytest tests/test_system.py tests/test_system_http.py
```

| Уровень | Что проверяем | Граница |
|---|---|---|
| Unit | Порядок, рабочие часы, длительность, пересечения, отмена | Чистые функции, без БД |
| API | HTTP-коды, сериализация, маршрутизация и валидация | FastAPI TestClient, дублёр сервисного слоя |
| Contract | Пять аргументов Notification Service, точность времени, вызовы только при успехе | Реальная логика + адаптер, строгий mock внешнего интерфейса |
| System | Жизненный цикл, конфликт, повторная бронь, рестарт | Настоящая SQLite, логика, HTTP; внешние уведомления заменены |

## История TDD

| Цикл | Red | Green | Refactor |
|---|---|---|---|
| Бизнес-правила | `00651d9` | `63e52dc` | `0959882` |
| Хранение | `a8418c5` | `4a559f1` | — |
| Notification | `b4a1ce1` | `fb89773` | — |
| HTTP API | `6e6b44f` | `4931331` | — |
| Сквозной HTTP | `fde2f39` | `0be47b7` | — |

- [PR #1 — бизнес-правила](https://github.com/radmickey/itmo-testing-pr6/pull/1)
- [PR #2 — хранение](https://github.com/radmickey/itmo-testing-pr6/pull/2)

Хеш коммита с полной реализацией: `0be47b7`. Хеш проверяемой ревизии: `git rev-parse HEAD`. Финальный хеш после слияния всех PR фиксируется в отчёте.
