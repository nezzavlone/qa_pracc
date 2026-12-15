# Шаблоны артефактов QA

## 1. Шаблон баг-репорта (`BUGS.md`)

```markdown
### BUG-XX: <Что сломано> в <где / ручка> при <при каких условиях>

- **Серьёзность (Severity):** Critical / Major / Minor / Trivial
- **Приоритет (Priority):** P0 / P1 / P2 / P3
- **Окружение:** <host>, <версия API / ОС / браузер>
- **Предусловия:** <что должно быть подготовлено>
- **Шаги воспроизведения:**
  1. Отправить запрос:
     ```bash
     curl -i -X POST "<host>/..." \
       -H "Authorization: Bearer <token>" \
       -H "Content-Type: application/json" \
       -d '{...}'
     ```
- **Фактический результат:** <HTTP-статус и тело ответа>
- **Ожидаемый результат:** <ожидаемый статус и поведение>
- **Автотест:** `test_api.py::test_...` (`TC-...`)
```

---

## 2. Шаблон таблицы тест-кейсов (`TESTCASES.md`)

```markdown
| ID | Название | Предусловия | Шаги | Ожидаемый результат | Техника / приоритет | Автотест |
|---|---|---|---|---|---|---|
| TC-01 | ... | P-USER | 1. ... | 200, ... | КЭ / High | `test_api.py::test_...` |
```

---

## 3. Базовый конфиг `pyproject.toml` (`pytest` + `ruff`)

```toml
[tool.pytest.ini_options]
addopts = "-ra --tb=short"
python_files = ["test_*.py"]

[tool.ruff]
line-length = 110
target-version = "py39"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "PT", "SIM", "RUF"]
ignore = ["RUF001", "RUF002", "RUF003"]

[tool.ruff.format]
quote-style = "double"
```

---

## 4. Шаблон фикстуры с `yield` (Setup + Teardown)

```python
from __future__ import annotations

import pytest
import requests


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
