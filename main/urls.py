from django.urls import path
from . import views

app_name = 'main'

urlpatterns = [
    path('', views.home, name='home'),
    path("set-session/", views.set_session, name="set_session"),
    path('cart/', views.cart_view, name='cart'),
    path("order/<int:order_id>/", views.order_detail, name="order_detail"),
    path('cart/add/', views.add_to_cart, name='add_to_cart'),
    path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('categories/', views.category_list_view, name='category_list'),
    path("checkout/offline/", views.offline_checkout, name="offline_checkout"),
    path('settings/', views.settings_view, name='setting'),
    path("api/telegram/customer/", views.TelegramCustomerAPIView.as_view()),
    path("api/checkout/<int:checkout_id>/",views.checkout_detail_api,name="checkout_detail_api"),
    path("checkout/offline/submit/", views.offline_checkout_submit, name="offline_checkout_submit"),
    path("checkout/offline/success/<int:order_id>/", views.offline_order_success, name="offline_order_success"),
    path("checkout/telegram/start/", views.telegram_checkout_start, name="telegram_checkout_start"),
    path('categories/<int:category_id>/', views.category_products_view, name='category_products'),
    path('cart/item/<int:item_id>/update/', views.cart_item_update, name='cart_item_update'),
    path('cart/item/<int:item_id>/remove/', views.cart_item_remove, name='cart_item_remove'),
]
