# Тест-кейсы: DummyJSON REST API (`https://dummyjson.com`)

## Область тестирования и допущения (Shift Left)

- **Тестируемые модули:** `Products`, `Auth`, `Carts`.
- **Особенности контракта DummyJSON:**
  - Мутирующие запросы (`POST /*/add`, `PUT`, `PATCH`, `DELETE`) эмулируются сервером и **не сохраняют** изменения в базе данных (повторный `GET` возвращает исходное состояние). Поэтому отсутствие персистентности после `POST`/`DELETE` не считается дефектом.
  - `POST /products/add` документирован как эхо-эндпоинт для мокирования произвольных полей, поэтому строгая схема полей в нём не проверяется как дефект. В отличие от него, `POST /carts/add` выполняет валидацию `userId`/`products` и бизнес-расчёт сумм (`total`, `discountedTotal`, `totalQuantity`), поэтому ошибки валидации и арифметики в нём трактуются как баги.
  - `POST /auth/login` выставляет cookies (`accessToken`, `refreshToken`); в автотестах cookie-хранилище отключено, чтобы не смешивать авторизованные и анонимные проверки.

## Предусловия

- **P-API:** Стенд `https://dummyjson.com` доступен по HTTPS.
- **P-CREDS:** Получены учётные данные демонстрационного пользователя через `GET /users/1` (логин и пароль не захардкожены).
- **P-AUTH:** Получена валидная пара `accessToken` и `refreshToken` через `POST /auth/login` с данными из `P-CREDS`.

---

## Модуль `Products`

| ID | Название | Предусловия | Шаги | Ожидаемый результат | Техника / приоритет | Автотест |
|---|---|---|---|---|---|---|
| TC-01 | Пагинация списка товаров (`limit`, `skip`) | P-API | 1. Отправить `GET /products?limit=5&skip=10`. | `200`, возвращено 5 товаров, `skip == 10`, `limit == 5`, `total > 0`, ID первого товара соответствует смещению. | КЭ / High | `test_api.py::test_products_pagination` |
| TC-02 | Граничные значения пагинации (`limit=0`, `skip > total`) | P-API | 1. Отправить `GET /products?limit=0`.<br>2. Отправить `GET /products?skip=99999&limit=5`. | 1. `200`, `len(products) == total`.<br>2. `200`, `products == []`, `limit == 0`. | ГЗ / Medium | `test_api.py::test_products_pagination_boundaries` |
| TC-03 | Невалидные параметры пагинации (`limit`/`skip`: `-1`, `"abc"`) | P-API | 1. Отправить `GET /products` с поочерёдной поломкой `limit` или `skip` (`-1`, `"abc"`). | `400`, в теле ответа есть `message` с описанием невалидного параметра. | ГЗ / High | `test_api.py::test_products_invalid_pagination` |
| TC-04 | Получение товара по ID и выборка полей `select` | P-API | 1. Отправить `GET /products/1`.<br>2. Отправить `GET /products?limit=2&select=title,price`. | 1. `200`, `id == 1`, присутствуют `title`, `price`, `category`.<br>2. `200`, каждый элемент содержит только ключи `id`, `title`, `price`. | КЭ / High | `test_api.py::test_get_product_by_id_and_select` |
| TC-05 | Несуществующий и невалидный ID товара (`0`, `-1`, `999999`, `"abc"`) | P-API | 1. Отправить `GET /products/{bad_id}` для каждого значения. | `404`, в ответе есть `message`. | ГЗ / High | `test_api.py::test_get_product_not_found` |
| TC-06 | Поиск товаров (`q=phone`, `q=""`, `q="   "`) | P-API | 1. `GET /products/search?q=phone`.<br>2. `GET /products/search?q=`.<br>3. `GET /products/search?q=%20%20%20`. | 1. `200`, `total > 0`, в результатах релевантные товары.<br>2. `200`, возвращён стандартный список (30 шт.).<br>3. `400`, сообщение об ошибке валидации `q`. | КЭ, ГЗ / Medium | `test_api.py::test_products_search` |
| TC-07 | Сортировка товаров по цене (`asc`/`desc`) и невалидный `order` | P-API | 1. `GET /products?limit=10&sortBy=price&order=asc&select=id,price`.<br>2. То же с `order=desc`.<br>3. То же с `order=invalid`. | 1. `200`, цены отсортированы по возрастанию.<br>2. `200`, цены отсортированы по убыванию.<br>3. `400`, сообщение об ошибке `order`. | КЭ, ТР / Medium | `test_api.py::test_products_sort` |
| TC-08 | Категории товаров (`category-list`, существующая и несуществующая категория) | P-API | 1. `GET /products/category-list`.<br>2. `GET /products/category/beauty`.<br>3. `GET /products/category/nonexistent-qa-cat`. | 1. `200`, непустой список строк, содержит `"beauty"`.<br>2. `200`, все товары имеют `category == "beauty"`.<br>3. `200`, `products == []`, `total == 0`. | КЭ / Medium | `test_api.py::test_products_categories` |
| TC-09 | Эмулированный CRUD товара и обработка ошибок (`POST`, `PUT`, `PATCH`, `DELETE`) | P-API | 1. `POST /products/add` с уникальным `title` и `price`.<br>2. `PUT /products/1` и `PATCH /products/1`.<br>3. `DELETE /products/1`.<br>4. `POST /products/add` с битым JSON.<br>5. `PUT`/`DELETE /products/999999`. | 1. `201`, возвращён `id` и переданные поля.<br>2. `200`, `title` обновлён.<br>3. `200`, `isDeleted == True` и `deletedOn`.<br>4. `400`.<br>5. `404`. | СП / High | `test_api.py::test_products_crud_lifecycle` |

---

## Модуль `Auth`

| ID | Название | Предусловия | Шаги | Ожидаемый результат | Техника / приоритет | Автотест |
|---|---|---|---|---|---|---|
| TC-10 | Успешный вход (`POST /auth/login`) и доступ к `/auth/me`, `/auth/products` | P-API, P-CREDS | 1. Отправить `POST /auth/login` с валидными `username`, `password`, `expiresInMins=30`.<br>2. Отправить `GET /auth/me` с `Bearer <accessToken>`.<br>3. Отправить `GET /auth/products?limit=2` с `Bearer <accessToken>`. | 1. `200`, получены непустые `accessToken` и `refreshToken`.<br>2. `200`, `username` совпадает с пользователем.<br>3. `200`, возвращено 2 товара. | КЭ / High | `test_api.py::test_auth_login_and_me` |
| TC-11 | Негативные кейсы входа (неверный пароль, неизвестный логин, пустые поля) | P-API, P-CREDS | 1. Отправить `POST /auth/login` с одной сломанной частью payload (неверный пароль / несуществующий логин / без пароля / без логина / `{}`). | `400`, в теле ответа присутствует `message`. | КЭ, ТР / High | `test_api.py::test_auth_login_invalid_credentials` |
| TC-12 | Валидация `expiresInMins` в `POST /auth/login` (`0`, `43200`, `-1`, `43201`, `"abc"`) | P-API, P-CREDS | 1. Проверить граничные валидные `0` и `43200`.<br>2. Проверить невалидные `-1`, `43201`, `"abc"`. | 1. `200`, выданы токены.<br>2. `400 Bad Request` (не `500`). | ГЗ, ПО / High | `test_api.py::test_auth_login_expires_validation` |
| TC-13 | Доступ к `/auth/me` и `/auth/products` без токена или с пустым `Bearer ` | P-API | 1. Отправить `GET /auth/me` и `GET /auth/products?limit=2` без заголовка `Authorization` и с `Authorization: Bearer `. | `401 Unauthorized`, в ответе есть `message`. | ТР / High | `test_api.py::test_auth_protected_missing_token` |
| TC-14 | Доступ к `/auth/me` и `/auth/products` с битым JWT или неверной схемой (`Basic`) | P-API, P-AUTH | 1. Отправить `GET /auth/me` и `GET /auth/products?limit=2` с `Bearer invalid.jwt.token` и `Basic <accessToken>`. | `401 Unauthorized` (не `500`). | ТР, ПО / High | `test_api.py::test_auth_protected_invalid_token` |
| TC-15 | Жизненный цикл обновления токена (`POST /auth/refresh`) | P-API, P-AUTH | 1. `POST /auth/refresh` с валидным `refreshToken`.<br>2. `POST /auth/refresh` с `{}`.<br>3. `POST /auth/refresh` с невалидным `refreshToken`. | 1. `200`, выдана новая пара токенов.<br>2. `401`.<br>3. `403`. | СП, ТР / High | `test_api.py::test_auth_refresh_flow` |
| TC-16 | Валидация `expiresInMins` в `POST /auth/refresh` (`-5`, `50000`) | P-API, P-AUTH | 1. Отправить `POST /auth/refresh` с валидным `refreshToken` и невалидным `expiresInMins` (`-5`, `50000`). | `400 Bad Request` (не `500`). | ГЗ, ПО / High | `test_api.py::test_auth_refresh_invalid_expires` |

---

## Модуль `Carts`

| ID | Название | Предусловия | Шаги | Ожидаемый результат | Техника / приоритет | Автотест |
|---|---|---|---|---|---|---|
| TC-17 | Чтение корзин (`GET /carts`, `/carts/1`, `/carts/user/1`, `404` для несуществующих) | P-API | 1. `GET /carts?limit=2`.<br>2. `GET /carts/1`.<br>3. `GET /carts/999999`.<br>4. `GET /carts/user/999999`. | 1. `200`, 2 корзины.<br>2. `200`, `id == 1`, `totalProducts == len(products)`.<br>3. `404`.<br>4. `404`. | КЭ / High | `test_api.py::test_carts_read_and_not_found` |
| TC-18 | Создание валидной корзины (`POST /carts/add`) и удаление (`DELETE /carts/1`) | P-API | 1. `POST /carts/add` с `userId=1`, `products=[{"id": 1, "quantity": 2}]`.<br>2. Проверить расчёт `total` и `totalQuantity`.<br>3. `DELETE /carts/1` и `DELETE /carts/999999`. | 1. `201`, `userId == 1`, `totalProducts == 1`, `totalQuantity == 2`, `total == round(price * 2, 2)`.<br>3. `200` (`isDeleted == True`) и `404`. | СП / High | `test_api.py::test_carts_add_and_delete` |
| TC-19 | Валидация обязательных полей при создании корзины | P-API | 1. `POST /carts/add` с `products=[]`.<br>2. `POST /carts/add` без `userId`.<br>3. `POST /carts/add` с `userId=999999`. | 1. `400`.<br>2. `400`.<br>3. `404`. | КЭ / High | `test_api.py::test_carts_add_required_fields` |
| TC-20 | Невалидное количество товара `quantity` (`-5`, `"abc"`, `1.5`) в `POST /carts/add` | P-API | 1. Отправить `POST /carts/add` с `userId=1` и `products=[{"id": 1, "quantity": bad_qty}]`. | `400 Bad Request`; корзина с отрицательной/нулевой/`null`/дробной суммой не создаётся. | ГЗ, ПО / High | `test_api.py::test_carts_add_invalid_quantity` |
| TC-21 | Добавление только несуществующего товара (`id=999999`) в `POST /carts/add` | P-API | 1. Отправить `POST /carts/add` с `userId=1` и `products=[{"id": 999999, "quantity": 2}]`. | `400` или `404`; пустая корзина (`products=[]`, `total=0`) не создаётся. | ПО / Medium | `test_api.py::test_carts_add_nonexistent_product` |
| TC-22 | Точность округления `total` при обновлении корзины `PUT /carts/1` с `merge: true` | P-API | 1. Отправить `PUT /carts/1` с `{"merge": true, "products": [{"id": 1, "quantity": 1}]}`.<br>2. Проверить, что `total == round(total, 2)`. | `200`, `total` округлён до 2 знаков после запятой без артефактов float. | ПО / Medium | `test_api.py::test_carts_update_merge_rounding` |
