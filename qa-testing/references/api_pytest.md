# Правила и шаблоны: REST API (`pytest` + `requests`)

## Ключевые правила
1. **Структура теста — AAA (Arrange, Act, Assert):**
   - Сначала всегда `assert resp.status_code == ...`, и **только после** вызывай `resp.json()`.
   - В негативных тестах соблюдай **правило одной поломки**: ломай ровно одно поле, все остальные обязательные поля оставляй валидными.
   - Однотипные негативные и граничные кейсы объединяй через `@pytest.mark.parametrize`.
2. **Изоляция и уборка:**
   - Генерируй уникальные данные (`uuid.uuid4().hex`) — не опирайся на чужие записи на общем стенде.
   - Удаляй созданные сущности в `yield`-teardown; не ставь жёсткий `assert == 200` на `DELETE` в teardown (объект уже мог быть удалён в тесте).
   - Подбирай `scope` фикстур осознанно: `scope="session"` для HTTP-сессии с `Retry`, `scope="module"` для read-only фикстур, `scope="function"` для изменяемых данных.
3. **Устойчивость и совместимость:**
   - Вешай `Retry` (`HTTPAdapter`) на временные сбои стенда (`502/503/504`, `connect`/`other`), задавай `timeout`.
   - Добавляй `from __future__ import annotations` при использовании `str | None` для совместимости с Python 3.9+.

## Шаблон `conftest.py` (сессия + фикстура с `yield`)

```python
from __future__ import annotations

import uuid

import pytest
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://example.com"


@pytest.fixture(scope="session")
def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Accept": "application/json"})
    retry = Retry(total=5, connect=5, read=3, other=5, backoff_factor=1, status_forcelist=(502, 503, 504), allowed_methods=None)
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


@pytest.fixture
def cleanup_items(session):
    to_delete: list[tuple[str, dict]] = []

    def _register(item_id: str | None, headers: dict) -> None:
        if item_id:
            to_delete.append((item_id, headers))

    yield _register

    for item_id, headers in to_delete:
        session.delete(f"{BASE_URL}/items/{item_id}", headers=headers, timeout=15)
```

## Шаблон параметризованного теста

```python
@pytest.mark.parametrize("bad_price", [-1, 0, "abc"])
def test_create_item_invalid_price(session, auth_headers, bad_price):
    payload = {"name": f"qa-{uuid.uuid4().hex[:6]}", "price": bad_price}
    resp = session.post(f"{BASE_URL}/items", json=payload, headers=auth_headers, timeout=15)
    assert resp.status_code == 400
```
