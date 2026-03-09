from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from django.db import models
from django.contrib.auth.models import User

class Category(models.Model):
    name = models.CharField(max_length=255)
    name_ru = models.CharField(max_length=255)
    def __str__(self): return self.name

class Color(models.Model):
    name = models.CharField(max_length=100)
    name_ru = models.CharField(max_length=100)
    hex_code = models.CharField(max_length=7, blank=True, null=True)
    def __str__(self): return self.name

class Size(models.Model):
    value = models.CharField(max_length=20)
    def __str__(self): return self.value



class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)

    name = models.CharField(max_length=255)
    name_ru = models.CharField(max_length=255)

    bio = models.TextField(blank=True)
    bio_ru = models.TextField(blank=True)

    base_price = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    photo = models.ImageField(upload_to='products/')
    photo2 = models.ImageField(upload_to='products/', blank=True, null=True)
    photo3 = models.ImageField(upload_to='products/', blank=True, null=True)
    photo4 = models.ImageField(upload_to='products/', blank=True, null=True)

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    @property
    def base_price_display(self):
        """
        12000.00 -> "12 000"
        """
        return "{:,.0f}".format(self.base_price).replace(",", " ")


class ProductColor(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='product_colors')
    color = models.ForeignKey(Color, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='product_colors/')

class ProductSize(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='product_sizes')
    size = models.ForeignKey(Size, on_delete=models.CASCADE)
    extra_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    @property
    def final_price(self):
        return self.product.base_price + self.extra_price
    
class Customer(models.Model):
    telegram_id = models.BigIntegerField(unique=True, verbose_name="Telegram ID")
    full_name = models.CharField(max_length=255, verbose_name="To'liq ismi")
    phone_number = models.CharField(max_length=20, verbose_name="Telefon raqami")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ro'yxatdan o'tgan vaqti")

    def __str__(self):
        return f"{self.full_name} ({self.telegram_id})"

    class Meta:
        verbose_name = "Mijoz"
        verbose_name_plural = "Mijozlar"

# --- SAVAT (CART) MODELLARI ---

class Cart(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='carts'
    )
    session_key = models.CharField(max_length=40, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Cart ({self.user or self.session_key})"

    @property
    def total_price_all(self):
        return sum(item.total_price for item in self.items.all())

    @property
    def total_price_display(self):
        return "{:,.0f}".format(self.total_price_all).replace(",", " ")
    
class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    color = models.ForeignKey(ProductColor, on_delete=models.SET_NULL, null=True, blank=True)
    size = models.ForeignKey(ProductSize, on_delete=models.SET_NULL, null=True, blank=True)
    logo = models.ImageField(upload_to='cart_logos/', blank=True, null=True)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.product} x {self.quantity}"

    @property
    def unit_price(self):
        base = self.product.base_price or 0
        extra = self.size.extra_price if self.size else 0
        return base + extra

    @property
    def total_price(self):
        return self.unit_price * self.quantity

    @property
    def total_price_display(self):
        return "{:,.0f}".format(self.total_price).replace(",", " ")

class Order(models.Model):

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders"
    )
    PAYMENT_METHODS = (
        ('online', 'Online (Payme / Click)'),
        ('cash', 'Naqd (Yetkazilganda)'),
    )

    STATUS_CHOICES = (
        ('pending', 'Kutilmoqda'),
        ('processing', 'Tayyorlanmoqda'),
        ('shipped', 'Yo‘lda'),
        ('completed', 'Yetkazildi'),
        ('canceled', 'Bekor qilindi'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders'
    )

    session_key = models.CharField(max_length=40, blank=True)

    # CHECKOUT MA'LUMOTLARI
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    address = models.TextField()

    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    payment_method = models.CharField(
        max_length=10,
        choices=PAYMENT_METHODS,
        default='cash'
    )

    is_paid = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} - {self.full_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product_name = models.CharField(max_length=255)
    color_name = models.CharField(max_length=100, blank=True, null=True)
    size_value = models.CharField(max_length=100, blank=True, null=True)

    quantity = models.PositiveIntegerField()
    price_at_order = models.DecimalField(max_digits=12, decimal_places=2)
    logo = models.ImageField(upload_to='order_logos/', blank=True, null=True)

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"

    @property
    def total_price(self):
        price = self.price_at_order or Decimal("0")
        qty = self.quantity or 0
        return price * qty


class CheckoutSession(models.Model):
    session_key = models.CharField(max_length=40, db_index=True)
    telegram_id = models.BigIntegerField(null=True, blank=True)

    cart_snapshot = models.JSONField()  # cart + items
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=10)
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.expires_at