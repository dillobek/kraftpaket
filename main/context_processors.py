from .models import Cart

def cart_info(request):
    # Agar session hali yaratilmagan bo'lsa (yangi foydalanuvchi), uni yaratamiz
    if not request.session.session_key:
        request.session.create()
    
    session_key = request.session.session_key
    
    # Session_key orqali savatni topamiz
    cart = Cart.objects.filter(session_key=session_key).first()
    
    if cart:
        # Savatdagi elementlar sonini hisoblaymiz
        count = cart.items.count()
    else:
        count = 0
        
    return {
        'global_cart_count': count
    }