# sales/context_processors.py
def cart_context(request):
    """Add cart count to all templates"""
    cart = request.session.get('cart', [])
    return {
        'cart_count': len(cart),
        'cart_total_items': sum(item['quantity'] for item in cart),
    }
