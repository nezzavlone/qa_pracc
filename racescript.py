import re
import requests
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import requests

BASE_URL = "https://qa-internship.avito.com"

# 1. Проверка гонки при регистрации (5 одновременных запросов с одним логином)
same_username = f"qa_race_{uuid.uuid4().hex[:8]}"


def register_same_user(_):
    response = requests.post(
        f"{BASE_URL}/api/1/register",
        json={"username": same_username, "password": "StrongPass123"},
        timeout=10,
    )
    return response.status_code


with ThreadPoolExecutor(max_workers=5) as pool:
    register_statuses = list(pool.map(register_same_user, range(5)))

print("Race register (ожидаем {201: 1, 409: 4}):", dict(Counter(register_statuses)))


# 2. Проверка гонки при удалении (5 одновременных DELETE одного объявления)
username = f"qa_race_delete_{uuid.uuid4().hex[:8]}"
password = "StrongPass123"

register_response = requests.post(
    f"{BASE_URL}/api/1/register",
    json={"username": username, "password": password},
    timeout=10,
)
seller_id = register_response.json()["id"]

auth_response = requests.post(
    f"{BASE_URL}/api/1/autorize",
    json={"username": username, "password": password},
    timeout=10,
)
access_token = auth_response.json()["accessToken"]
headers = {"Authorization": f"Bearer {access_token}"}

create_response = requests.post(
    f"{BASE_URL}/api/1/item",
    headers=headers,
    json={
        "sellerID": seller_id,
        "name": "race-delete-check",
        "price": 1000,
        "statistics": {"likes": 1, "viewCount": 1, "contacts": 1},
    },
    timeout=10,
)
status_text = create_response.json()["status"]
item_id = re.search(r"[0-9a-f-]{36}", status_text).group(0)


def delete_same_item(_):
    response = requests.delete(
        f"{BASE_URL}/api/2/item/{item_id}",
        headers=headers,
        timeout=10,
    )
    return response.status_code


with ThreadPoolExecutor(max_workers=5) as pool:
    delete_statuses = list(pool.map(delete_same_item, range(5)))

print("Race delete (ожидаем {200: 1, 404: 4}):", dict(Counter(delete_statuses)))
