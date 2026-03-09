from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Cart,
    CartItem,
    Category,
    Color,
    Customer,
    Order,
    OrderItem,
    Size,
    Product,
    ProductColor,
    ProductSize
)

# ===================== CATEGORY =====================
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'name_ru')
    search_fields = ('name', 'name_ru')


# ===================== COLOR =====================
@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'name_ru', 'hex_code')
    search_fields = ('name', 'name_ru')


# ===================== SIZE =====================
@admin.register(Size)
class SizeAdmin(admin.ModelAdmin):
    list_display = ('id', 'value')
    search_fields = ('value',)


# ===================== PRODUCT COLOR INLINE (RANG → RASM) =====================
class ProductColorInline(admin.TabularInline):
    model = ProductColor
    extra = 1
    autocomplete_fields = ('color',)
    fields = ('color', 'image', 'image_preview')
    readonly_fields = ('image_preview',)

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="height:40px;border-radius:4px;" />',
                obj.image.url
            )
        return "-"

    image_preview.short_description = "Preview"


# ===================== PRODUCT SIZE INLINE (RAZMER → NARX) =====================
class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 1
    autocomplete_fields = ('size',)
    fields = ('size', 'extra_price')


# ===================== PRODUCT =====================
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'name',
        'category',
        'base_price',
        'is_active',
        'main_image'
    )

    list_filter = ('category', 'is_active')
    search_fields = ('name', 'name_ru', 'bio', 'bio_ru')
    list_editable = ('base_price', 'is_active')

    inlines = (
        ProductColorInline,  # rang → rasm
        ProductSizeInline,   # razmer → narx
    )

    fieldsets = (
        ("Asosiy ma'lumotlar", {
            'fields': (
                'category',
                'name',
                'name_ru',
                'base_price',
                'is_active',
            )
        }),
        ("Tavsif", {
            'fields': (
                'bio',
                'bio_ru',
            )
        }),
        ("Asosiy rasm", {
            'fields': ('photo',)
        }),
        ("Qo‘shimcha rasmlar", {
            'fields': (
                'photo2',
                'photo3',
                'photo4',
            )
        }),
    )

    def main_image(self, obj):
        if obj.photo:
            return format_html(
                '<img src="{}" style="height:50px;border-radius:6px;" />',
                obj.photo.url
            )
        return "-"

    main_image.short_description = "Rasm"


# ===================== PRODUCT COLOR =====================
@admin.register(ProductColor)
class ProductColorAdmin(admin.ModelAdmin):
    list_display = ('id', 'product', 'color')
    search_fields = ('product__name', 'color__name')


# ===================== PRODUCT SIZE =====================
@admin.register(ProductSize)
class ProductSizeAdmin(admin.ModelAdmin):
    list_display = ('id', 'product', 'size', 'extra_price')
    list_editable = ('extra_price',)
    search_fields = ('product__name', 'size__value')


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'telegram_id', 'phone_number', 'created_at')
    search_fields = ('full_name', 'telegram_id', 'phone_number')
    readonly_fields = ('created_at',) # Bu maydonni o'zgartirib bo'lmaydi


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ('total_price',)
    fields = ('product', 'color', 'size', 'quantity', 'logo', 'total_price')


# =========================
# ORDER ADMIN
# =========================

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('total_price',)
    fields = (
        'product_name',
        'color_name',
        'size_value',
        'quantity',
        'price_at_order',
        'total_price',
        'logo',
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "phone",
        "items_with_variants",
        "total_amount",
        "is_paid",
        "status",
        "created_at",
    )

    # 🔥 Tepada filterlar
    list_filter = (
        "status",
        "payment_method",
        "is_paid",
        "created_at",
        "customer",
    )

    search_fields = (
        "full_name",
        "phone",
        "customer__full_name",
        "customer__telegram_id",
    )

    ordering = ("-created_at",)

    inlines = [OrderItemInline]

    readonly_fields = ("created_at",)

    fieldsets = (
        ("👤 Mijoz ma'lumotlari", {
            "fields": (
                "customer",
                "full_name",
                "phone",
                "address",
            )
        }),
        ("💳 To‘lov va holat", {
            "fields": (
                "total_amount",
                "payment_method",
                "is_paid",
                "status",
            )
        }),
        ("🕒 Vaqt", {
            "fields": ("created_at",)
        }),
    )

    # 🔥 Rang + razmer ko‘rsatish
    def items_with_variants(self, obj):
        items = obj.items.all()

        if not items:
            return "-"

        html = "<br>".join(
            f"<b>{item.product_name}</b> "
            f"({item.color_name or '-'} / {item.size_value or '-'})"
            for item in items
        )

        return format_html(html)

    items_with_variants.short_description = "Mahsulotlar"

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = (
        'order',
        'product_name',
        'quantity',
        'price_at_order',
        'total_price',
    )
    readonly_fields = ('total_price',)
