import json
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
import requests
from .models import Cart, CartItem, Customer, Order, OrderItem, Product, Category, ProductColor, ProductSize, \
    CheckoutSession
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
import base64
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import json

from .models import Customer



def send_order_to_telegram(order):
    items_text = ""

    for item in order.items.all():
        items_text += f"""
📦 <b>{item.product_name}</b>
   🎨 Rang: {item.color_name or "Tanlanmagan"}
   📏 O'lcham: {item.size_value or "Tanlanmagan"}
   🔢 Miqdor: {item.quantity}
   💵 Narx: {item.price_at_order} so'm
   💰 Jami: {item.total_price} so'm

"""

    message = f"""
🛒 <b>YANGI BUYURTMA</b>

🆔 ID: {order.id}
👤 Mijoz: {order.full_name}
📞 Telefon: {order.phone}
📍 Manzil: {order.address}

{items_text}

💰 <b>Umumiy summa:</b> {order.total_amount} so'm
💳 To'lov: {order.get_payment_method_display()}
📦 Status: {order.get_status_display()}
"""

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage",
            data={
                "chat_id": settings.TELEGRAM_CHANNEL_ID,
                "text": message,
                "parse_mode": "HTML"
            },
            timeout=10
        )

        print("Telegram javob:", response.text)

    except Exception as e:
        print("Telegram xato:", e)




@method_decorator(csrf_exempt, name="dispatch")
class TelegramCustomerAPIView(View):

    # 🔎 CUSTOMER TEKSHIRISH (GET)
    def get(self, request):
        telegram_id = request.GET.get("telegram_id")

        if not telegram_id:
            return JsonResponse(
                {"error": "telegram_id required"},
                status=400
            )

        customer = Customer.objects.filter(
            telegram_id=telegram_id
        ).first()

        if not customer:
            return JsonResponse({"exists": False})

        return JsonResponse({
            "exists": True,
            "full_name": customer.full_name,
            "phone_number": customer.phone_number,
        })


    # 💾 CUSTOMER CREATE / UPDATE (POST)
    def post(self, request):
        try:
            data = json.loads(request.body)
        except:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        telegram_id = data.get("telegram_id")
        full_name = data.get("full_name")
        phone_number = data.get("phone_number")

        if not telegram_id:
            return JsonResponse(
                {"error": "telegram_id required"},
                status=400
            )

        customer, created = Customer.objects.update_or_create(
            telegram_id=telegram_id,
            defaults={
                "full_name": full_name,
                "phone_number": phone_number
            }
        )

        return JsonResponse({
            "created": created,
            "full_name": customer.full_name,
            "phone_number": customer.phone_number
        })


def order_detail(request, order_id):
    telegram_id = request.session.get("telegram_id")

    if not telegram_id:
        return redirect("main:home")

    customer = get_object_or_404(
        Customer,
        telegram_id=telegram_id
    )

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=customer
    )

    return render(
        request,
        "order_detail.html",
        {"order": order}
    )








def settings_view(request):
    get_lang(request)

    telegram_id = request.session.get("telegram_id")

    if not telegram_id:
        return redirect("main:home")

    customer = get_object_or_404(
        Customer,
        telegram_id=telegram_id
    )

    orders = Order.objects.filter(
        customer=customer
    ).order_by("-created_at")

    return render(
        request,
        "setting.html",
        {
            "customer": customer,
            "orders": orders,
        }
    )
def get_lang(request):
    """
    URL yoki session orqali tilni aniqlaydi
    ?lang=uz yoki ?lang=ru
    """
    lang = request.GET.get('lang')
    if lang in ['uz', 'ru']:
        request.session['lang'] = lang

    return request.session.get('lang', 'uz')


def home(request):
    lang = get_lang(request)

    # Eng so‘nggi 12 ta mahsulot
    products = Product.objects.filter(
        is_active=True
    ).order_by('-id')[:12]

    categories = Category.objects.all()

    context = {
        'lang': lang,
        'products': products,
        'categories': categories,
    }

    return render(request, 'home.html', context)

def product_detail(request, id):
    product = get_object_or_404(Product, id=id, is_active=True)

    related_products = Product.objects.filter(
        category=product.category,
        is_active=True
    ).exclude(id=product.id)[:4]

    lang = get_lang(request)

    return render(request, 'product_detail.html', {
        'product': product,
        'related_products': related_products,
        'lang': lang
    })


def get_cart(request):
    if not request.session.session_key:
        request.session.create()

    cart, _ = Cart.objects.get_or_create(
        session_key=request.session.session_key,
        defaults={"user": request.user if request.user.is_authenticated else None}
    )
    return cart

# =====================================================
# 🛒 CART VIEW
# =====================================================
def cart_view(request):
    cart = get_cart(request)
    return render(request, 'cart.html', {'cart': cart})


# =====================================================
# ➕ ADD TO CART (LOGIN TALAB QILINMAYDI)
# =====================================================
@require_POST
def add_to_cart(request):
    cart = get_cart(request)

    product_id = request.POST.get('product_id')
    color_id = request.POST.get('color_id')
    size_id = request.POST.get('size_id')
    quantity = request.POST.get('quantity')
    logo = request.FILES.get('logo')

    if not all([product_id, color_id, size_id, quantity]):
        return JsonResponse(
            {'success': False, 'message': "Ma'lumotlar yetarli emas"},
            status=400
        )

    product = get_object_or_404(Product, id=product_id)
    color = get_object_or_404(ProductColor, id=color_id)
    size = get_object_or_404(ProductSize, id=size_id)

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        color=color,
        size=size,
        defaults={
            'quantity': int(quantity),
            'logo': logo
        }
    )

    if not created:
        cart_item.quantity += int(quantity)
        if logo:
            cart_item.logo = logo
        cart_item.save()

    return JsonResponse({
    'success': True,
    'message': "Savatga qo‘shildi",
    'cart_count': cart.items.count()
})

# =====================================================
# COSTUMER INFO VIA TG ID
# =====================================================

def set_session(request):
    if request.method == "POST":
        data = json.loads(request.body)
        telegram_id = data.get("telegram_id")

        if Customer.objects.filter(telegram_id=telegram_id).exists():
            request.session["telegram_id"] = telegram_id
            return JsonResponse({"status": "ok"})

        return JsonResponse({"status": "not_registered"}, status=400)

# =====================================================
# ✏️ CART ITEM UPDATE
# =====================================================
def cart_item_update(request, item_id):
    cart = get_cart(request)
    item = get_object_or_404(CartItem, id=item_id, cart=cart)

    if request.method == 'POST':
        qty = request.POST.get('quantity')
        if qty and int(qty) > 0:
            item.quantity = int(qty)
            item.save()

    return redirect('main:cart')


# =====================================================
# ❌ CART ITEM REMOVE
# =====================================================
def cart_item_remove(request, item_id):
    cart = get_cart(request)
    item = get_object_or_404(CartItem, id=item_id, cart=cart)
    item.delete()
    return redirect('main:cart')


# =====================================================
# 📂 CATEGORY LIST
# =====================================================
def category_list_view(request):
    lang = get_lang(request)
    categories = Category.objects.all()

    return render(request, 'category_list.html', {
        'categories': categories,
        'lang': lang
    })


# =====================================================
# 📦 CATEGORY PRODUCTS
# =====================================================
def category_products_view(request, category_id):
    lang = get_lang(request)

    category = get_object_or_404(Category, id=category_id)
    products = Product.objects.filter(category=category)

    return render(request, 'category_products.html', {
        'category': category,
        'products': products,
        'lang': lang
    })  


def offline_checkout(request):
    lang = get_lang(request)
    cart = get_cart(request)
    return render(request, "offline_checkout.html", {
        'lang': lang,
        "cart": cart
    })

def checkout_detail_api(request, checkout_id):
    try:
        checkout = CheckoutSession.objects.get(id=checkout_id)
    except CheckoutSession.DoesNotExist:
        return JsonResponse({"error": "not_found"}, status=404)

    if checkout.expires_at < timezone.now():
        checkout.delete()
        return JsonResponse({"error": "expired"}, status=400)

    return JsonResponse({
        "id": checkout.id,
        "total_amount": float(checkout.total_amount),
        "expires_at": checkout.expires_at.isoformat()
    })

@require_POST
def offline_checkout_submit(request):

    if not request.session.session_key:
        request.session.create()

    cart = get_cart(request)

    if not cart.items.exists():
        messages.error(request, "Savatcha bo‘sh!")
        return redirect("main:cart")

    telegram_id = request.session.get("telegram_id")
    customer = None

    if telegram_id:
        customer = Customer.objects.filter(
            telegram_id=telegram_id
        ).first()

    order = Order.objects.create(
        customer=customer,
        user=request.user if request.user.is_authenticated else None,
        session_key=request.session.session_key,
        full_name=request.POST.get("full_name"),
        phone=request.POST.get("phone"),
        address=request.POST.get("address"),
        total_amount=cart.total_price_all,
        payment_method="cash",
        is_paid=False,
        status="pending"
    )

    for item in cart.items.all():
        OrderItem.objects.create(
            order=order,
            product_name=item.product.name,
            color_name=item.color.color.name if item.color else "",
            size_value=item.size.size.value if item.size else "",
            quantity=item.quantity,
            price_at_order=item.unit_price,
            logo=item.logo if hasattr(item, 'logo') else None
        )

    # 🔥 Telegramga yuborish
    send_order_to_telegram(order)

    cart.delete()

    return redirect("main:offline_order_success", order.id)



def offline_order_success(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id
    )

    return render(
        request,
        "offline_order_success.html",
        {
            "order": order
        }
    )


def generate_telegram_pay_link(order):
    BOT_USERNAME = "Kraft_paket_bot"  # @ belgisiz

    return f"https://t.me/{BOT_USERNAME}?start=pay_{order.id}"




def telegram_checkout_start(request):
    cart = get_cart(request)

    # 🔐 Cart snapshot
    snapshot = []
    for item in cart.items.all():
        snapshot.append({
            "product_name": item.product.name,
            "color": item.color.color.name if item.color else "",
            "size": item.size.size.value if item.size else "",
            "quantity": item.quantity,
            "price": float(item.unit_price),
        })

    checkout = CheckoutSession.objects.create(
        session_key=request.session.session_key,
        cart_snapshot=snapshot,
        total_amount=cart.total_price_all,
        expires_at=timezone.now() + timedelta(minutes=10)
    )

    bot_username = "Kraft_paket_bot"
    deeplink = f"https://t.me/{bot_username}?start=checkout_{checkout.id}"

    return redirect(deeplink)




