def can_register(age):
    if age >= 18:
        return True
    return False


def delivery_cost(order_sum):
    if order_sum <= 0:
        raise ValueError("Неверная сумма")
    if order_sum >= 3000:
        return 0
    return 350


def get_grade(score):
    if score < 0 or score > 100:
        raise ValueError("Неверный балл")
    if score >= 90:
        return "5"
    if score >= 75:
        return "4"
    if score >= 50:
        return "3"
    return "2"

def is_valid_price(price):
    if price >= 1 and price <= 1_000_000:
        return True
    return False

def vip_discount(is_vip, total):
    if is_vip and total >= 5000:
        return total * 0.1
    return 0

def is_positive_even(n):
    if n > 0 and n % 2 == 0:
        return True
    return False

def is_valid_password(password):
    if 8 <= len(password) <= 64 and password.strip() != '':
        return True
    return False

def is_valid_title(title):
    if len(title) > 0 and len(title) <= 50 and title.strip() != '':
        return True
    return False

def is_same_login(input_login, saved_login):
    return input_login.strip().lower() == saved_login.strip().lower()


def promo_discount(code):
    if code.strip().upper() == "AVITO2026":
        return 20
    return 0

def is_valid_email(email):
    if email.count('@') != 1:
        return False
    local, domain = email.split('@')
    if local != '' and '.' in domain:
        return True
    return False

def mask_phone(phone : str) -> str:
    if len(phone) < 4:
        raise ValueError('Error')
    return "***" + phone[-4:]

def avg_rating(ratings):
    if len(ratings) == 0:
        return 0
    else:
        return sum(ratings) / len(ratings)

def max_price(prices):
        if len(prices) == 0:
            return None
        best = prices[0]
        for p in prices:
            if p > best:
                best = p
        return best

def count_active(items):
        count = 0
        for item in items:
            status = item.get('status')
            if status == "active":
                count = count + 1
        return count

def filter_by_price(items, max_p):
    result = []
    for item in items:
        price = item.get('price')
        if price is not None and price <= max_p:
            result.append(item)
    return result

def has_duplicates(tags):
    return len(tags) != len(set(tags))

def can_delete_item(item, current_user_id, is_admin):
    if item["deleted"] == False and (item["seller_id"] == current_user_id or is_admin == True):
        return True
    return False

def validate_item(data):
    name = data.get("name")
    price = data.get("price")
    return (
    isinstance(name, str) and name !="" and
    isinstance(price, str) and price >= 0
    )
