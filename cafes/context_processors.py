def cart_count(request):
    """Adds cart_count to every template."""
    return {'cart_count': sum(request.session.get('cart', {}).values())}
