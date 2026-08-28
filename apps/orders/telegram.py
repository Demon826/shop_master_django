import requests
from django.conf import settings


def send_telegram_order_notification(order, is_paid=False):
    """
    Отправка структурированного уведомления о заказе администратору в Telegram.
    """
    bot_token = getattr(settings, 'TELEGRAM_BOT_TOKEN', None)
    chat_id = getattr(settings, 'TELEGRAM_ADMIN_CHAT_ID', None)

    if not bot_token or not chat_id:
        print("[Telegram Bot] Ошибка: Токен или Chat ID не указаны в settings.py")
        return False

    status_badge = "✅ ОПЛАЧЕН (СБП/ЮKassa)" if is_paid else "🆕 СОЗДАН (Ожидает оплаты)"

    # Формируем список позиций заказа
    items_text = ""
    for idx, item in enumerate(order.items.all(), 1):
        items_text += f"{idx}. <b>{item.product.name}</b> — {item.quantity} шт. × {item.price} ₽ = <code>{item.get_cost()} ₽</code>\n"

    # Текст сообщения с HTML-разметкой
    message = (
        f"📦 <b>ЗАКАЗ #{order.id}</b>\n"
        f"Статус: <b>{status_badge}</b>\n\n"
        f"👤 <b>Покупатель:</b> {order.first_name} {order.last_name}\n"
        f"📞 <b>Телефон:</b> <code>{order.phone}</code>\n"
        f"✉️ <b>Email:</b> {order.email}\n"
        f"📍 <b>Адрес:</b> {order.address}\n\n"
        f"🛒 <b>Состав заказа:</b>\n"
        f"{items_text}\n"
        f"💰 <b>ИТОГО К ОПЛАТЕ: {order.get_total_cost()} ₽</b>"
    )

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"[Telegram Bot] Ошибка отправки запроса: {e}")
        return False