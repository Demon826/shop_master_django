import os
import requests
from django.conf import settings
from django.utils import timezone

from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Регистрируем шрифт с поддержкой кириллицы (Windows не имеет DejaVu по умолчанию,
# поэтому шрифт ищется в нескольких типичных местах)
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]

_FONT_REGISTERED = False


def _register_fonts():
    global _FONT_REGISTERED
    if _FONT_REGISTERED:
        return
    regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if not os.path.exists(regular):
        regular = "C:/Windows/Fonts/arial.ttf"
        bold = "C:/Windows/Fonts/arialbd.ttf"
    pdfmetrics.registerFont(TTFont("Receipt", regular))
    pdfmetrics.registerFont(TTFont("Receipt-Bold", bold))
    _FONT_REGISTERED = True


def generate_receipt_pdf(order):
    """Формирует PDF-чек по заказу и возвращает путь к файлу."""
    _register_fonts()

    output_dir = os.path.join(settings.BASE_DIR, "tmp_receipts")
    os.makedirs(output_dir, exist_ok=True)
    file_path = os.path.join(output_dir, f"receipt_order_{order.id}.pdf")

    doc = SimpleDocTemplate(
        file_path, pagesize=A5,
        leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=15 * mm, bottomMargin=15 * mm
    )

    title_style = ParagraphStyle("title", fontName="Receipt-Bold", fontSize=16, leading=20, spaceAfter=6)
    normal_style = ParagraphStyle("normal", fontName="Receipt", fontSize=10, leading=14)
    small_style = ParagraphStyle("small", fontName="Receipt", fontSize=8, leading=11, textColor=colors.grey)
    header_cell = ParagraphStyle("header_cell", fontName="Receipt-Bold", fontSize=9, leading=12, textColor=colors.white)
    cell_style = ParagraphStyle("cell", fontName="Receipt", fontSize=9, leading=12)

    story = []
    story.append(Paragraph("Кассовый чек", title_style))
    story.append(Paragraph(f"Заказ №{order.id}", normal_style))
    story.append(Paragraph(f"Дата оплаты: {timezone.localtime(order.created).strftime('%d.%m.%Y %H:%M')}", small_style))
    if order.payment_id:
        story.append(Paragraph(f"ID платежа: {order.payment_id}", small_style))
    story.append(Spacer(1, 10))

    story.append(Paragraph("Покупатель", ParagraphStyle("h2", fontName="Receipt-Bold", fontSize=11, spaceAfter=4)))
    story.append(Paragraph(f"{order.first_name} {order.last_name}", normal_style))
    story.append(Paragraph(f"Тел.: {order.phone}", normal_style))
    story.append(Paragraph(f"Email: {order.email}", normal_style))
    story.append(Paragraph(f"Адрес: {order.address}", normal_style))
    story.append(Spacer(1, 12))

    data = [[
        Paragraph("Товар", header_cell),
        Paragraph("Кол-во", header_cell),
        Paragraph("Цена", header_cell),
        Paragraph("Сумма", header_cell),
    ]]
    for item in order.items.all():
        data.append([
            Paragraph(item.product.name, cell_style),
            Paragraph(str(item.quantity), cell_style),
            Paragraph(f"{item.price} ₽", cell_style),
            Paragraph(f"{item.get_cost()} ₽", cell_style),
        ])

    table = Table(data, colWidths=[70 * mm, 20 * mm, 25 * mm, 25 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#212529")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
    ]))
    story.append(table)
    story.append(Spacer(1, 14))

    total_style = ParagraphStyle("total", fontName="Receipt-Bold", fontSize=13)
    story.append(Paragraph(f"ИТОГО: {order.get_total_cost()} ₽", total_style))
    story.append(Spacer(1, 6))
    story.append(Paragraph("Оплачено через СБП / ЮKassa", small_style))

    doc.build(story)
    return file_path


def send_telegram_receipt(order):
    """Генерирует PDF-чек и отправляет его в Telegram как документ."""
    bot_token = getattr(settings, 'TELEGRAM_BOT_TOKEN', None)
    chat_id = getattr(settings, 'TELEGRAM_ADMIN_CHAT_ID', None)

    if not bot_token or not chat_id:
        print("[Telegram Bot] Ошибка: Токен или Chat ID не указаны в settings.py")
        return False

    try:
        file_path = generate_receipt_pdf(order)
    except Exception as e:
        print(f"[Receipt] Ошибка генерации PDF: {e}")
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendDocument"

    try:
        with open(file_path, "rb") as f:
            files = {"document": (os.path.basename(file_path), f, "application/pdf")}
            data = {
                "chat_id": chat_id,
                "caption": f"🧾 Чек по заказу #{order.id}",
            }
            response = requests.post(url, data=data, files=files, timeout=15)

        if response.status_code != 200:
            print(f"[Telegram Bot] Ошибка отправки чека: {response.status_code} — {response.text}")
            return False
        return True
    except Exception as e:
        print(f"[Telegram Bot] Ошибка отправки запроса: {e}")
        return False
    finally:
        # Убираем временный файл
        try:
            os.remove(file_path)
        except OSError:
            pass