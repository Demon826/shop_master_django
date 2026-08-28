import base64
import json
import uuid
from decimal import Decimal
import requests
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Order, OrderItem
from .forms import OrderCreateForm
from .telegram import send_telegram_order_notification
from .receipt import send_telegram_receipt
from apps.cart.cart import Cart


def create_sbp_payment(order, request):
    """Инициализация платежа в ЮKassa через Basic Auth"""
    shop_id = str(settings.YOOKASSA_SHOP_ID).strip()
    secret_key = str(settings.YOOKASSA_SECRET_KEY).strip()

    idempotence_key = str(uuid.uuid4())
    return_url = request.build_absolute_uri(reverse('orders:payment_success', args=[order.id]))

    auth_pair = f"{shop_id}:{secret_key}"
    encoded_auth = base64.b64encode(auth_pair.encode('utf-8')).decode('utf-8')

    headers = {
        "Authorization": f"Basic {encoded_auth}",
        "Idempotence-Key": idempotence_key,
        "Content-Type": "application/json"
    }

    payload = {
        "amount": {
            "value": f"{order.get_total_cost():.2f}",
            "currency": "RUB"
        },
        "confirmation": {
            "type": "redirect",
            "return_url": return_url
        },
        "capture": True,
        "description": f"Оплата заказа #{order.id}"
    }

    response = requests.post(
        "https://api.yookassa.ru/v3/payments",
        headers=headers,
        data=json.dumps(payload),
        timeout=15
    )

    data = response.json()
    if response.status_code not in (200, 201):
        raise Exception(f"Ошибка API ЮKassa ({response.status_code}): {data}")

    return data


def order_create(request):
    cart = Cart(request)
    if len(cart) == 0:
        return redirect('catalog:product_list')

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            if request.user.is_authenticated:
                order.user = request.user
            order.save()

            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    price=item['price'],
                    quantity=item['quantity']
                )
            cart.clear()

            # Создание платежа в ЮKassa
            try:
                payment_data = create_sbp_payment(order, request)
                order.payment_id = payment_data.get('id')
                order.save()

                confirmation_url = payment_data['confirmation']['confirmation_url']
                return redirect(confirmation_url)
            except Exception as e:
                print("=" * 50)
                print(f"ОШИБКА ПЛАТЕЖА: {e}")
                print("=" * 50)
                return render(request, 'orders/order_created.html', {'order': order, 'error': str(e)})
    else:
        initial_data = {}
        if request.user.is_authenticated:
            initial_data = {
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email,
                'phone': request.user.phone,
                'address': request.user.address,
            }
        form = OrderCreateForm(initial=initial_data)
    return render(request, 'orders/order_create.html', {'cart': cart, 'form': form})


def payment_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'orders/payment_success.html', {'order': order})


@csrf_exempt
@require_POST
def yookassa_webhook(request):
    """Обработчик Webhook от платежного шлюза"""
    try:
        event_json = json.loads(request.body.decode('utf-8'))
        event_type = event_json.get('event')
        payment_obj = event_json.get('object', {})

        if event_type == "payment.succeeded":
            payment_id = payment_obj.get('id')
            if payment_id:
                order = Order.objects.filter(payment_id=payment_id).first()
                if order:
                    order.paid = True
                    order.save()
                    # Отправляем уведомление об успешной оплате и PDF-чек
                    send_telegram_order_notification(order, is_paid=True)
                    send_telegram_receipt(order)

        return HttpResponse(status=200)
    except Exception:
        return HttpResponse(status=400)