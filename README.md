# ShopMaster — интернет-магазин на Django

Учебный/pet-проект интернет-магазина с полным циклом покупки: каталог товаров, корзина,
оформление заказа, оплата через ЮKassa (СБП) и уведомления в Telegram.

## Возможности

- Каталог товаров с категориями и поиском
- Корзина на сессиях
- Регистрация/авторизация, кастомная модель пользователя (телефон, адрес)
- Личный кабинет с историей заказов
- Оплата через ЮKassa (СБП) — создание платежа через REST API
- Подтверждение оплаты через вебхук ЮKassa
- Уведомления о заказах в Telegram-бот
- Автоматическая генерация и отправка PDF-чека по каждой оплате

## Стек

Python, Django, PostgreSQL/SQLite, Bootstrap 5, ЮKassa API, Telegram Bot API, ReportLab

## Установка

```bash
git clone <ваш-репозиторий>
cd ecommerce_project
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# заполните .env своими значениями (ключи ЮKassa, токен Telegram-бота и т.д.)

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Переменные окружения

См. `.env.example`. Обязательные для работы оплаты и уведомлений:

- `YOOKASSA_SHOP_ID`, `YOOKASSA_SECRET_KEY` — ключи из личного кабинета ЮKassa
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ADMIN_CHAT_ID` — токен бота и ID чата для уведомлений

## Тестирование вебхуков локально

Для получения вебхуков от ЮKassa на localhost используется [ngrok](https://ngrok.com):

```bash
ngrok http 8000
```

Полученный публичный URL нужно прописать в личном кабинете ЮKassa (Интеграция → HTTP-уведомления)
как `https://<ваш-адрес>.ngrok-free.app/orders/webhook/yookassa/`.
