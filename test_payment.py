import base64
import json
import uuid
import requests

# 1. ВСТАВЬ СВОИ ДАННЫЕ (без пробелов по краям)
SHOP_ID = "518359".strip()
SECRET_KEY = "test_*gG2EF2_6qMqNFpvT9p9cSf0LM5ZN2ctfvH0tr4YVlFnw".strip()

# 2. Формируем заголовок Basic Auth
auth_pair = f"{SHOP_ID}:{SECRET_KEY}"
encoded_auth = base64.b64encode(auth_pair.encode("utf-8")).decode("utf-8")

headers = {
    "Authorization": f"Basic {encoded_auth}",
    "Idempotence-Key": str(uuid.uuid4()),
    "Content-Type": "application/json",
}

payload = {
    "amount": {"value": "100.00", "currency": "RUB"},
    "confirmation": {
        "type": "redirect",
        "return_url": "http://127.0.0.1:8000/orders/success/1/",
    },
    "capture": True,
    "description": "Тестовый заказ через СБП",
}

response = requests.post(
    "https://api.yookassa.ru/v3/payments",
    headers=headers,
    data=json.dumps(payload),
    timeout=15,
)

print(f"Статус: {response.status_code}")
res_json = response.json()
print("Ответ сервера:", json.dumps(res_json, indent=2, ensure_ascii=False))

if response.status_code in (200, 201):
    print("\n ССЫЛКА НА ОПЛАТУ:")
    print(res_json["confirmation"]["confirmation_url"])