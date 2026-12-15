# Баг-репорты: DummyJSON REST API (`https://dummyjson.com`)

---

### BUG-01: Возвращается HTTP 500 вместо 401 в `GET /auth/me` и `GET /auth/products` при передаче невалидного JWT или неверной схемы авторизации

- **Серьёзность (Severity):** Major
- **Приоритет (Priority):** P1
- **Окружение:** `https://dummyjson.com`, REST API (проверено из macOS, Python 3.11 / `requests` 2.31.0)
- **Предусловия:** Cookie `accessToken` не установлены в запросе.
- **Шаги воспроизведения:**
  1. Отправить запрос с некорректным JWT-токеном:
     ```bash
     curl -i -X GET "https://dummyjson.com/auth/me" \
       -H "Authorization: Bearer invalid.jwt.token"
     ```
  2. Повторить для `GET https://dummyjson.com/auth/products?limit=2` и/или с неверной схемой `Authorization: Basic <access_token>`.
- **Фактический результат:** `HTTP 500 Internal Server Error`, тело ответа `{"message":"invalid token"}`.
- **Ожидаемый результат:** `HTTP 401 Unauthorized` с понятным сообщением об ошибке авторизации (аналогично кейсам без заголовка и с пустым `Bearer `, где сервер возвращает `401`).
- **Автотест:** `test_api.py::test_auth_protected_invalid_token` (`TC-14`)

---

### BUG-02: Возвращается HTTP 500 вместо 400 в `POST /auth/login` и `POST /auth/refresh` при невалидном значении `expiresInMins`

- **Серьёзность (Severity):** Major
- **Приоритет (Priority):** P1
- **Окружение:** `https://dummyjson.com`, REST API (проверено из macOS, Python 3.11 / `requests` 2.31.0)
- **Предусловия:** Получены валидные `<username>` и `<password>` тестового пользователя из `GET https://dummyjson.com/users/1` (и `<refresh_token>` из успешного `POST /auth/login` для проверки `/auth/refresh`).
- **Шаги воспроизведения:**
  1. Отправить запрос с отрицательным, нечисловым (`"abc"`) или превышающим максимум (`43201`) значением `expiresInMins`:
     ```bash
     curl -i -X POST "https://dummyjson.com/auth/login" \
       -H "Content-Type: application/json" \
       -d '{"username":"<username>","password":"<password>","expiresInMins":-1}'
     ```
  2. Повторить для `POST https://dummyjson.com/auth/refresh` с валидным `refreshToken` и `"expiresInMins": -5` или `"expiresInMins": 50000`.
- **Фактический результат:** `HTTP 500 Internal Server Error`, тело ответа во всех случаях (включая `-1` и `"abc"`) одинаковое: `{"message":"Maximum access token expire time can be 43200 minutes"}`.
- **Ожидаемый результат:** `HTTP 400 Bad Request` с корректным сообщением валидации параметра `expiresInMins` (допустимое положительное число не больше 43200).
- **Автотест:** `test_api.py::test_auth_login_expires_validation` (`TC-12`), `test_api.py::test_auth_refresh_invalid_expires` (`TC-16`)

---

### BUG-03: Отсутствует валидация `quantity` в `POST /carts/add` — при отрицательных, строковых и дробных значениях создаётся корзина с отрицательной, `null` или дробной суммой

- **Серьёзность (Severity):** Major
- **Приоритет (Priority):** P1
- **Окружение:** `https://dummyjson.com`, REST API (проверено из macOS, Python 3.11 / `requests` 2.31.0)
- **Предусловия:** В каталоге существует пользователь `id=1` и товар `id=1`.
- **Шаги воспроизведения:**
  1. Отправить запрос с отрицательным количеством товара:
     ```bash
     curl -i -X POST "https://dummyjson.com/carts/add" \
       -H "Content-Type: application/json" \
       -d '{"userId":1,"products":[{"id":1,"quantity":-5}]}'
     ```
  2. Повторить с `"quantity": "abc"` и `"quantity": 1.5`.
- **Фактический результат:**
  - Для `quantity: -5`: `HTTP 201 Created`, `total: -49.95`, `discountedTotal: -45`, `totalQuantity: -5`.
  - Для `quantity: "abc"`: `HTTP 201 Created`, `quantity: null`, `total: null`, `discountedTotal: null`, `totalQuantity: null` (`NaN` сериализован в `null`).
  - Для `quantity: 1.5`: `HTTP 201 Created`, `quantity: 1.5`, `total: 14.985`, `totalQuantity: 1.5`.
- **Ожидаемый результат:** `HTTP 400 Bad Request` с сообщением об ошибке валидации `quantity` (ожидается целое положительное число).
- **Автотест:** `test_api.py::test_carts_add_invalid_quantity` (`TC-20`)

---

### BUG-04: Ошибка округления числа с плавающей точкой (`total: 13047.869999999997`) в `PUT /carts/1` при `merge: true`

- **Серьёзность (Severity):** Minor
- **Приоритет (Priority):** P2
- **Окружение:** `https://dummyjson.com`, REST API (проверено из macOS, Python 3.11 / `requests` 2.31.0)
- **Предусловия:** Существует корзина `id=1` и товар `id=1`.
- **Шаги воспроизведения:**
  1. Отправить запрос на обновление корзины с флагом `merge: true`:
     ```bash
     curl -i -X PUT "https://dummyjson.com/carts/1" \
       -H "Content-Type: application/json" \
       -d '{"merge":true,"products":[{"id":1,"quantity":1}]}'
     ```
- **Фактический результат:** `HTTP 200 OK`, поле `"total": 13047.869999999997` (потеря точности арифметики IEEE 754).
- **Ожидаемый результат:** `HTTP 200 OK`, денежная сумма `"total"` округлена до 2 знаков после запятой (`13047.87`).
- **Автотест:** `test_api.py::test_carts_update_merge_rounding` (`TC-22`)

---

### BUG-05: Создаётся пустая корзина (`HTTP 201`) в `POST /carts/add` при передаче только несуществующего товара

- **Серьёзность (Severity):** Minor
- **Приоритет (Priority):** P2
- **Окружение:** `https://dummyjson.com`, REST API (проверено из macOS, Python 3.11 / `requests` 2.31.0)
- **Предусловия:** Существует пользователь `id=1`, товар с `id=999999` отсутствует.
- **Шаги воспроизведения:**
  1. Отправить запрос:
     ```bash
     curl -i -X POST "https://dummyjson.com/carts/add" \
       -H "Content-Type: application/json" \
       -d '{"userId":1,"products":[{"id":999999,"quantity":2}]}'
     ```
- **Фактический результат:** `HTTP 201 Created`, тело ответа `{"id":209,"products":[],"total":0,"discountedTotal":0,"userId":1,"totalProducts":0,"totalQuantity":0}` — несуществующий товар молча отброшен, и создана пустая корзина, хотя прямой запрос с `"products": []` отклоняется с `400 {"message":"products can not be empty"}`.
- **Ожидаемый результат:** `HTTP 400 Bad Request` или `HTTP 404 Not Found` с указанием, что переданный товар не найден / список валидных товаров пуст.
- **Автотест:** `test_api.py::test_carts_add_nonexistent_product` (`TC-21`)
