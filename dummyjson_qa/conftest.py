from __future__ import annotations

from collections.abc import Callable, Iterator
from http.cookiejar import DefaultCookiePolicy

import pytest
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://dummyjson.com"
TIMEOUT = 15


@pytest.fixture(scope="session")
def session() -> Iterator[requests.Session]:
    s = requests.Session()
    s.headers.update({"Accept": "application/json"})
    s.cookies.set_policy(DefaultCookiePolicy(allowed_domains=[]))
    retry = Retry(
        total=5,
        connect=5,
        read=3,
        other=5,
        backoff_factor=1,
        status_forcelist=(502, 503, 504),
        allowed_methods=None,
    )
    s.mount("https://", HTTPAdapter(max_retries=retry))
    yield s
    s.close()


@pytest.fixture(scope="session")
def demo_credentials(session: requests.Session) -> dict[str, str]:
    resp = session.get(f"{BASE_URL}/users/1", timeout=TIMEOUT)
    assert resp.status_code == 200, f"Cannot load demo user: {resp.status_code} {resp.text}"
    user = resp.json()
    return {"username": user["username"], "password": user["password"]}


@pytest.fixture(scope="session")
def auth_tokens(session: requests.Session, demo_credentials: dict[str, str]) -> dict[str, str]:
    payload = {
        "username": demo_credentials["username"],
        "password": demo_credentials["password"],
        "expiresInMins": 30,
    }
    resp = session.post(f"{BASE_URL}/auth/login", json=payload, timeout=TIMEOUT)
    assert resp.status_code == 200, f"Auth login failed: {resp.status_code} {resp.text}"
    data = resp.json()
    return {
        "accessToken": data["accessToken"],
        "refreshToken": data["refreshToken"],
        "username": data["username"],
    }


@pytest.fixture(scope="session")
def auth_headers(auth_tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {auth_tokens['accessToken']}"}


@pytest.fixture
def cleanup_products(session: requests.Session) -> Iterator[Callable[[int | None], None]]:
    created_ids: list[int] = []

    def _register(product_id: int | None) -> None:
        if product_id is not None:
            created_ids.append(product_id)

    yield _register

    for product_id in created_ids:
        session.delete(f"{BASE_URL}/products/{product_id}", timeout=TIMEOUT)
