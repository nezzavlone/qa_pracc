import pytest
import requests

BASE_URL="https://api.avito.ru/v1"

@pytest.fixture
def token():
    resp = requests.post(BASE_URL+"/login", json = {"username":"qa_user", "password":"StrongPassword123"})
    assert resp.status_code == 201
    return resp.json()["access_token"]


@pytest.fixture
def ad_id(token):
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.post(f"{BASE_URL}/ads/{new_id}", headers=headers, json={"title":"Тестовый диван", "price":5000})
    assert resp.status_code == 200
    new_id = resp.json()["id"]

    yield new_id

    requests.delete(BASE_URL+"/ads/"+new_id, headers=headers)
    assert resp.status_code == 200
