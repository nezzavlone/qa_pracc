from __future__ import annotations

import uuid
from collections.abc import Callable

import pytest
import requests

from conftest import BASE_URL, TIMEOUT

# --- Products (TC-01 .. TC-09) ---


def test_products_pagination(session: requests.Session) -> None:
    """TC-01: Пагинация списка товаров (limit, skip)."""
    resp = session.get(f"{BASE_URL}/products", params={"limit": 5, "skip": 10}, timeout=TIMEOUT)

    assert resp.status_code == 200
    data = resp.json()
    assert data["limit"] == 5
    assert data["skip"] == 10
    assert data["total"] > 15
    assert len(data["products"]) == 5
    assert data["products"][0]["id"] == 11


def test_products_pagination_boundaries(session: requests.Session) -> None:
    """TC-02: Граничные значения пагинации (limit=0, skip > total)."""
    all_resp = session.get(f"{BASE_URL}/products", params={"limit": 0}, timeout=TIMEOUT)
    assert all_resp.status_code == 200
    all_data = all_resp.json()
    assert len(all_data["products"]) == all_data["total"]
    assert all_data["limit"] == all_data["total"]

    empty_resp = session.get(f"{BASE_URL}/products", params={"skip": 99999, "limit": 5}, timeout=TIMEOUT)
    assert empty_resp.status_code == 200
    empty_data = empty_resp.json()
    assert empty_data["products"] == []
    assert empty_data["limit"] == 0


@pytest.mark.parametrize(
    "params",
    [
        {"limit": -1},
        {"limit": "abc"},
        {"skip": -1, "limit": 2},
        {"skip": "abc", "limit": 2},
    ],
)
def test_products_invalid_pagination(session: requests.Session, params: dict[str, object]) -> None:
    """TC-03: Невалидные параметры пагинации возвращают 400."""
    resp = session.get(f"{BASE_URL}/products", params=params, timeout=TIMEOUT)

    assert resp.status_code == 400
    assert "message" in resp.json()


def test_get_product_by_id_and_select(session: requests.Session) -> None:
    """TC-04: Получение товара по ID и выборка полей select."""
    resp = session.get(f"{BASE_URL}/products/1", timeout=TIMEOUT)
    assert resp.status_code == 200
    product = resp.json()
    assert product["id"] == 1
    assert isinstance(product["title"], str)
    assert product["title"]
    assert isinstance(product["price"], (int, float))
    assert product["price"] > 0
    assert isinstance(product["category"], str)
    assert product["category"]

    sel_resp = session.get(
        f"{BASE_URL}/products",
        params={"limit": 2, "select": "title,price"},
        timeout=TIMEOUT,
    )
    assert sel_resp.status_code == 200
    items = sel_resp.json()["products"]
    assert len(items) == 2
    for item in items:
        assert set(item.keys()) == {"id", "title", "price"}


@pytest.mark.parametrize("bad_id", [0, -1, 999999, "abc"])
def test_get_product_not_found(session: requests.Session, bad_id: object) -> None:
    """TC-05: Несуществующий и невалидный ID товара возвращают 404."""
    resp = session.get(f"{BASE_URL}/products/{bad_id}", timeout=TIMEOUT)

    assert resp.status_code == 404
    assert "message" in resp.json()


def test_products_search(session: requests.Session) -> None:
    """TC-06: Поиск товаров по ключевому слову и граничные значения q."""
    resp = session.get(f"{BASE_URL}/products/search", params={"q": "phone"}, timeout=TIMEOUT)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] > 0
    assert len(data["products"]) > 0

    empty_resp = session.get(f"{BASE_URL}/products/search", params={"q": ""}, timeout=TIMEOUT)
    assert empty_resp.status_code == 200
    assert len(empty_resp.json()["products"]) == 30

    spaces_resp = session.get(f"{BASE_URL}/products/search", params={"q": "   "}, timeout=TIMEOUT)
    assert spaces_resp.status_code == 400
    assert "message" in spaces_resp.json()


def test_products_sort(session: requests.Session) -> None:
    """TC-07: Сортировка товаров по цене (asc/desc) и невалидный order."""
    asc_resp = session.get(
        f"{BASE_URL}/products",
        params={"limit": 10, "sortBy": "price", "order": "asc", "select": "id,price"},
        timeout=TIMEOUT,
    )
    assert asc_resp.status_code == 200
    asc_prices = [p["price"] for p in asc_resp.json()["products"]]
    assert asc_prices == sorted(asc_prices)

    desc_resp = session.get(
        f"{BASE_URL}/products",
        params={"limit": 10, "sortBy": "price", "order": "desc", "select": "id,price"},
        timeout=TIMEOUT,
    )
    assert desc_resp.status_code == 200
    desc_prices = [p["price"] for p in desc_resp.json()["products"]]
    assert desc_prices == sorted(desc_prices, reverse=True)

    bad_resp = session.get(
        f"{BASE_URL}/products",
        params={"limit": 3, "sortBy": "price", "order": "invalid"},
        timeout=TIMEOUT,
    )
    assert bad_resp.status_code == 400
    assert "message" in bad_resp.json()


def test_products_categories(session: requests.Session) -> None:
    """TC-08: Список категорий и фильтрация по категории."""
    cats_resp = session.get(f"{BASE_URL}/products/category-list", timeout=TIMEOUT)
    assert cats_resp.status_code == 200
    categories = cats_resp.json()
    assert isinstance(categories, list)
    assert "beauty" in categories

    beauty_resp = session.get(f"{BASE_URL}/products/category/beauty", timeout=TIMEOUT)
    assert beauty_resp.status_code == 200
    beauty_items = beauty_resp.json()["products"]
    assert len(beauty_items) > 0
    assert all(item["category"] == "beauty" for item in beauty_items)

    missing_resp = session.get(f"{BASE_URL}/products/category/nonexistent-qa-cat", timeout=TIMEOUT)
    assert missing_resp.status_code == 200
    missing_data = missing_resp.json()
    assert missing_data["products"] == []
    assert missing_data["total"] == 0


def test_products_crud_lifecycle(
    session: requests.Session,
    cleanup_products: Callable[[int | None], None],
) -> None:
    """TC-09: Эмулированный CRUD товара и негативные проверки."""
    unique_title = f"QA-Item-{uuid.uuid4().hex[:8]}"
    create_resp = session.post(
        f"{BASE_URL}/products/add",
        json={"title": unique_title, "price": 123.45},
        timeout=TIMEOUT,
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    cleanup_products(created.get("id"))
    assert created["title"] == unique_title
    assert created["price"] == 123.45

    put_title = f"QA-Updated-{uuid.uuid4().hex[:6]}"
    put_resp = session.put(f"{BASE_URL}/products/1", json={"title": put_title}, timeout=TIMEOUT)
    assert put_resp.status_code == 200
    assert put_resp.json()["title"] == put_title

    patch_title = f"QA-Patched-{uuid.uuid4().hex[:6]}"
    patch_resp = session.patch(f"{BASE_URL}/products/1", json={"title": patch_title}, timeout=TIMEOUT)
    assert patch_resp.status_code == 200
    assert patch_resp.json()["title"] == patch_title

    del_resp = session.delete(f"{BASE_URL}/products/1", timeout=TIMEOUT)
    assert del_resp.status_code == 200
    del_data = del_resp.json()
    assert del_data["isDeleted"] is True
    assert "deletedOn" in del_data

    bad_json_resp = session.post(
        f"{BASE_URL}/products/add",
        data="{invalid-json",
        headers={"Content-Type": "application/json"},
        timeout=TIMEOUT,
    )
    assert bad_json_resp.status_code == 400

    assert session.put(f"{BASE_URL}/products/999999", json={"title": "x"}, timeout=TIMEOUT).status_code == 404
    assert session.delete(f"{BASE_URL}/products/999999", timeout=TIMEOUT).status_code == 404


# --- Auth (TC-10 .. TC-16) ---


def test_auth_login_and_me(
    session: requests.Session,
    auth_tokens: dict[str, str],
    auth_headers: dict[str, str],
) -> None:
    """TC-10: Успешный вход и доступ к /auth/me и /auth/products."""
    assert auth_tokens["accessToken"]
    assert auth_tokens["refreshToken"]

    me_resp = session.get(f"{BASE_URL}/auth/me", headers=auth_headers, timeout=TIMEOUT)
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == auth_tokens["username"]

    prod_resp = session.get(
        f"{BASE_URL}/auth/products",
        params={"limit": 2},
        headers=auth_headers,
        timeout=TIMEOUT,
    )
    assert prod_resp.status_code == 200
    assert len(prod_resp.json()["products"]) == 2


@pytest.mark.parametrize(
    "case_name",
    ["wrong_password", "nonexistent_user", "missing_password", "missing_username", "empty_body"],
)
def test_auth_login_invalid_credentials(
    session: requests.Session,
    demo_credentials: dict[str, str],
    case_name: str,
) -> None:
    """TC-11: Негативные кейсы POST /auth/login (правило одной поломки)."""
    payloads: dict[str, dict[str, str]] = {
        "wrong_password": {
            "username": demo_credentials["username"],
            "password": f"wrong-{uuid.uuid4().hex[:8]}",
        },
        "nonexistent_user": {
            "username": f"ghost-{uuid.uuid4().hex[:8]}",
            "password": demo_credentials["password"],
        },
        "missing_password": {"username": demo_credentials["username"]},
        "missing_username": {"password": demo_credentials["password"]},
        "empty_body": {},
    }
    resp = session.post(f"{BASE_URL}/auth/login", json=payloads[case_name], timeout=TIMEOUT)

    assert resp.status_code == 400
    assert "message" in resp.json()


@pytest.mark.parametrize(
    ("expires_in_mins", "expected_status"),
    [
        (0, 200),
        (43200, 200),
        (-1, 400),
        (43201, 400),
        ("abc", 400),
    ],
)
def test_auth_login_expires_validation(
    session: requests.Session,
    demo_credentials: dict[str, str],
    expires_in_mins: object,
    expected_status: int,
) -> None:
    """TC-12: Границы и валидация expiresInMins в POST /auth/login."""
    payload = {
        "username": demo_credentials["username"],
        "password": demo_credentials["password"],
        "expiresInMins": expires_in_mins,
    }
    resp = session.post(f"{BASE_URL}/auth/login", json=payload, timeout=TIMEOUT)

    assert resp.status_code == expected_status, (
        f"BUG-02: POST /auth/login with expiresInMins={expires_in_mins!r} returned "
        f"{resp.status_code} ({resp.text}) instead of {expected_status}"
    )


@pytest.mark.parametrize("endpoint", ["/auth/me", "/auth/products?limit=2"])
@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer "}])
def test_auth_protected_missing_token(
    session: requests.Session,
    endpoint: str,
    headers: dict[str, str],
) -> None:
    """TC-13: Доступ к защищённым ручкам без токена и с пустым Bearer."""
    resp = session.get(f"{BASE_URL}{endpoint}", headers=headers, timeout=TIMEOUT)

    assert resp.status_code == 401
    assert "message" in resp.json()


@pytest.mark.parametrize("endpoint", ["/auth/me", "/auth/products?limit=2"])
@pytest.mark.parametrize("header_mode", ["malformed_jwt", "wrong_scheme"])
def test_auth_protected_invalid_token(
    session: requests.Session,
    auth_tokens: dict[str, str],
    endpoint: str,
    header_mode: str,
) -> None:
    """TC-14: Доступ к защищённым ручкам с битым JWT или неверной схемой."""
    auth_value = (
        "Bearer invalid.jwt.token"
        if header_mode == "malformed_jwt"
        else f"Basic {auth_tokens['accessToken']}"
    )
    resp = session.get(f"{BASE_URL}{endpoint}", headers={"Authorization": auth_value}, timeout=TIMEOUT)

    assert resp.status_code == 401, (
        f"BUG-01: GET {endpoint} with {header_mode} returned {resp.status_code} ({resp.text}) instead of 401"
    )


def test_auth_refresh_flow(session: requests.Session, auth_tokens: dict[str, str]) -> None:
    """TC-15: Жизненный цикл обновления токена POST /auth/refresh."""
    ok_resp = session.post(
        f"{BASE_URL}/auth/refresh",
        json={"refreshToken": auth_tokens["refreshToken"], "expiresInMins": 30},
        timeout=TIMEOUT,
    )
    assert ok_resp.status_code == 200
    refreshed = ok_resp.json()
    assert refreshed["accessToken"]
    assert refreshed["refreshToken"]

    empty_resp = session.post(f"{BASE_URL}/auth/refresh", json={}, timeout=TIMEOUT)
    assert empty_resp.status_code == 401

    bad_resp = session.post(
        f"{BASE_URL}/auth/refresh",
        json={"refreshToken": "invalid.refresh.token"},
        timeout=TIMEOUT,
    )
    assert bad_resp.status_code == 403


@pytest.mark.parametrize("bad_expires", [-5, 50000])
def test_auth_refresh_invalid_expires(
    session: requests.Session,
    auth_tokens: dict[str, str],
    bad_expires: int,
) -> None:
    """TC-16: Валидация expiresInMins в POST /auth/refresh."""
    resp = session.post(
        f"{BASE_URL}/auth/refresh",
        json={"refreshToken": auth_tokens["refreshToken"], "expiresInMins": bad_expires},
        timeout=TIMEOUT,
    )

    assert resp.status_code == 400, (
        f"BUG-02: POST /auth/refresh with expiresInMins={bad_expires!r} returned "
        f"{resp.status_code} ({resp.text}) instead of 400"
    )


# --- Carts (TC-17 .. TC-22) ---


def test_carts_read_and_not_found(session: requests.Session) -> None:
    """TC-17: Чтение списка корзин, корзины по ID и 404 для несуществующих."""
    list_resp = session.get(f"{BASE_URL}/carts", params={"limit": 2}, timeout=TIMEOUT)
    assert list_resp.status_code == 200
    assert len(list_resp.json()["carts"]) == 2

    cart_resp = session.get(f"{BASE_URL}/carts/1", timeout=TIMEOUT)
    assert cart_resp.status_code == 200
    cart = cart_resp.json()
    assert cart["id"] == 1
    assert cart["totalProducts"] == len(cart["products"])

    assert session.get(f"{BASE_URL}/carts/999999", timeout=TIMEOUT).status_code == 404
    assert session.get(f"{BASE_URL}/carts/user/999999", timeout=TIMEOUT).status_code == 404


def test_carts_add_and_delete(session: requests.Session) -> None:
    """TC-18: Создание валидной корзины, проверка суммы и удаление."""
    prod_resp = session.get(f"{BASE_URL}/products/1", timeout=TIMEOUT)
    assert prod_resp.status_code == 200
    unit_price = prod_resp.json()["price"]

    add_resp = session.post(
        f"{BASE_URL}/carts/add",
        json={"userId": 1, "products": [{"id": 1, "quantity": 2}]},
        timeout=TIMEOUT,
    )
    assert add_resp.status_code == 201
    cart = add_resp.json()
    assert cart["userId"] == 1
    assert cart["totalProducts"] == 1
    assert cart["totalQuantity"] == 2
    assert cart["total"] == round(unit_price * 2, 2)

    del_resp = session.delete(f"{BASE_URL}/carts/1", timeout=TIMEOUT)
    assert del_resp.status_code == 200
    assert del_resp.json()["isDeleted"] is True

    assert session.delete(f"{BASE_URL}/carts/999999", timeout=TIMEOUT).status_code == 404


@pytest.mark.parametrize(
    ("payload", "expected_status"),
    [
        ({"userId": 1, "products": []}, 400),
        ({"products": [{"id": 1, "quantity": 2}]}, 400),
        ({"userId": 999999, "products": [{"id": 1, "quantity": 2}]}, 404),
    ],
)
def test_carts_add_required_fields(
    session: requests.Session,
    payload: dict[str, object],
    expected_status: int,
) -> None:
    """TC-19: Валидация обязательных полей в POST /carts/add."""
    resp = session.post(f"{BASE_URL}/carts/add", json=payload, timeout=TIMEOUT)

    assert resp.status_code == expected_status
    assert "message" in resp.json()


@pytest.mark.parametrize("bad_quantity", [-5, "abc", 1.5])
def test_carts_add_invalid_quantity(session: requests.Session, bad_quantity: object) -> None:
    """TC-20: Невалидное количество quantity в POST /carts/add."""
    payload = {"userId": 1, "products": [{"id": 1, "quantity": bad_quantity}]}
    resp = session.post(f"{BASE_URL}/carts/add", json=payload, timeout=TIMEOUT)

    assert resp.status_code == 400, (
        f"BUG-03: POST /carts/add with quantity={bad_quantity!r} returned "
        f"{resp.status_code} ({resp.text}) instead of 400"
    )


def test_carts_add_nonexistent_product(session: requests.Session) -> None:
    """TC-21: Добавление только несуществующего товара в POST /carts/add."""
    payload = {"userId": 1, "products": [{"id": 999999, "quantity": 2}]}
    resp = session.post(f"{BASE_URL}/carts/add", json=payload, timeout=TIMEOUT)

    assert resp.status_code in (400, 404), (
        f"BUG-05: POST /carts/add with nonexistent product id=999999 returned "
        f"{resp.status_code} ({resp.text}) instead of 400/404"
    )


def test_carts_update_merge_rounding(session: requests.Session) -> None:
    """TC-22: Точность округления total при PUT /carts/1 с merge=True."""
    resp = session.put(
        f"{BASE_URL}/carts/1",
        json={"merge": True, "products": [{"id": 1, "quantity": 1}]},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 200
    total = resp.json()["total"]
    assert total == round(total, 2), (
        f"BUG-04: PUT /carts/1 (merge=true) returned unrounded float total={total!r} "
        f"instead of {round(total, 2)!r}"
    )
