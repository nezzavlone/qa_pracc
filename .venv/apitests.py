import pytest
import requests

BASE_URL = "https://api.avito.ru/v1/"


def test_create_promocode_success():

    payload = {"code":"SALE20", "discount":"20"}
    headers = {"Authorization": f"Bearer {token}"}

    resp = requests.post(f"{BASE_URL}/promocodes", json=payload, headers=headers)

    assert resp.status_code == 201
    body = resp.json()

    assert isinstance(body["id"], int)
    assert body["id"] > 0
    assert body["code"] == "SALE20"
    assert body["doscount"] == "20"
    assert body["active"] is True

@pytest.mark.parametrize("discount", [-10, 0, 91, "abc"])
def test_create_invalid_promocode(discount, token):
    payload = {"code":"SALE20", "discount":discount}
    headers = {"Authorization": f"Bearer {token}"}

    resp = requests.post(f"{BASE_URL}/promocodes", json=payload, headers=headers)

    assert resp.status_code == 400


def test_search_filter_params():

    resp = requests.get(f"{BASE_URL}/ads", params={"category":"phones", "max_price":50000})

    assert resp.status_code == 200
    items = resp.json()

    assert isinstance(items, list)
    for item in items :
        assert item["category"] == "phones"
        assert item["price"] <= 50000

@pytest.mark.parametrize("max_price", [-100])
def test_max_price_negative(max_price):
    resp = requests.get(f"{BASE_URL}/ads", params={"max_price":max_price})
    assert resp.status_code == 400

def test_delete_ad(ads_id, token):
    headers = {"Authorization": f"Bearer {token}"}

    del_resp = requests.delete(f"{BASE_URL}/ads/{ads_id}", headers=headers)
    assert del_resp.status_code == 200

    get_resp = requests.get(f"{BASE_URL}/ads/{ads_id}", headers=headers)
    assert get_resp.status_code == 200

def test_update_price(ad_id, token):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"price":"15000"}
    resp = requests.patch(f"{BASE_URL}/ads/{ad_id}",  headers=headers, json=payload)

    assert resp.status_code == 200
    assert resp.json()["price"] == 15000

    resp = requests.get(f"{BASE_URL}/ads/{ad_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["price"] == 15000

def test_update_foreign_ad_forbidden(ad_id, other_token):
    headers = {"Authorization": f"Bearer {other_token}"}
    payload = {"price":1}
    resp = requests.patch(f"{BASE_URL}/ads/{ad_id}", json=payload, headers=headers)
    assert resp.status_code == 403

    resp = requests.get(f"{BASE_URL}/ads/{ad_id}", headers=headers)
    assert resp.status_code == 200

    price = resp.json()["price"]
    assert price != 1

@pytest.mark.parametrize("bad_price", [-50, 0, "free"])
def test_update_ad_invalid_price(token, ad_id, bad_price):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"price":bad_price}
    resp = requests.patch(f"{BASE_URL}/ads/{ad_id}", json=payload, headers=headers)
    assert resp.status_code == 400

def test_add_to_cart_and_check(token):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"item_id":77, "quantity":2}

    resp = requests.post(f"{BASE_URL}/cart", json=payload, headers=headers)
    assert resp.status_code == 200
    cart_id = resp.json()["cart_id"]

    resp = requests.get(f"{BASE_URL}/ads/{cart_id}", headers=headers)
    body = resp.json()

    assert resp.status_code == 200
    assert body["total"] == 1000
    assert (len(body["items"])) == 1
    assert body["items"][0]["item_id"] == 77

def test_favorites_lifecycle(token, ad_id):
     headers = {"Authorization": f"Bearer {token}"}
     payload = {"ad_id":ad_id}

     resp = requests.post(f"{BASE_URL}/favorites", json=payload, headers=headers)
     assert resp.status_code == 201
     body = resp.json()

     assert body["ad_id"] == ad_id
     assert body["saved"] is True

     resp = requests.get(f"{BASE_URL}/favorites/", headers=headers)
     assert resp.status_code == 200
     body = resp.json()

     assert ad_id in body["ad_ids"]

     resp = requests.delete(f"{BASE_URL}/favorites/{ad_id}", headers=headers)
     assert resp.status_code == 200

     resp = requests.get(f"{BASE_URL}/ads/{ad_id}", headers=headers)
     assert resp.status_code == 200
     assert ad_id not in body["ad_ids"]



def test_create_review_success(token, seller_id):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"seller_id":seller_id,"rating":5, "text":"Отличный продавец"}

    resp = requests.post(f"{BASE_URL}/reviews", json=payload, headers=headers)

    assert resp.status_code == 201
    body = resp.json()

    assert body["seller_id"] == seller_id
    assert body["rating"] == 5
    assert body["text"] == "Отличный продавец"

@pytest.mark.parametrize("bad_rating", [0, 6, -1])
def test_create_review_invalid_rating(token, seller_id, bad_rating):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"seller_id":seller_id, "rating":bad_rating, "text":"Отличный продавец"}

    resp = requests.post(f"{BASE_URL}/reviews", json=payload, headers=headers)
    assert resp.status_code == 400


def test_ads_limit_and_sort():
    resp = requests.get(f"{BASE_URL}/ads", params={"limit":5, "sort":"price_asc"})
    assert resp.status_code == 200

    items = resp.json()
    assert isinstance(items, list)
    assert len(items) <= 5

    prices = [item["price"] for item in items]
    assert prices == sorted(prices)

@pytest.mark.parametrize("bad_limit", [-0, -1, 101])
def test_ads_invalid_limit(bad_limit):
    resp = requests.get(f"{BASE_URL}/ads", params={"limit":bad_limit})
    assert resp.status_code == 400

def test_create_order_success(token, ad_id):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"ad_id":ad_id, "delivery_type":"courier", "status":"created"}
    resp = requests.post(f"{BASE_URL}/orders", json=payload, headers=headers)
    assert resp.status_code == 201

    body = resp.json()

    assert body["status"] == "created"
    assert body["ad_id"] == ad_id
    order_id = body["order_id"]
    get_resp = requests.get(f"{BASE_URL}/orders/{order_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["status"] == "created"

@pytest.mark.parametrize("bad_delivery", ["drone", "", 123])
def test_create_order_invalid_delivery(token, ad_id, bad_delivery):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"ad_id":ad_id, "delivery_type":bad_delivery}
    resp = requests.post(f"{BASE_URL}/orders", json=payload, headers=headers)
    assert resp.status_code == 400
