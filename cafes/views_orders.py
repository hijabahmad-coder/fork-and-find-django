import uuid
from datetime import datetime, timedelta

from django.contrib import messages
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from accounts.mixins import RoleRequiredMixin

from .models import MenuItem, Order, OrderItem

Status = Order.Status
NEXT = {Status.PENDING: Status.PREPARING, Status.PREPARING: Status.READY,
        Status.READY: Status.PICKED_UP}


class StudentView(RoleRequiredMixin, View):
    required_role = 'student'


class OwnerView(RoleRequiredMixin, View):
    required_role = 'owner'


def cart_lines(cart):
    """Prices always come from the database."""
    items = MenuItem.objects.in_bulk([int(i) for i in cart])
    lines = [{'item': items[int(i)], 'qty': q, 'subtotal': items[int(i)].price * q}
             for i, q in cart.items() if int(i) in items]
    return lines, sum(line['subtotal'] for line in lines)


class Cart(StudentView):
    def get(self, request):
        lines, total = cart_lines(request.session.get('cart', {}))
        request.session.setdefault('token', str(uuid.uuid4()))
        return render(request, 'orders/cart.html', {
            'lines': lines, 'total': total, 'token': request.session['token']})


class CartUpdate(StudentView):
    """quantity 0 removes the item."""
    def post(self, request, item_id):
        item = get_object_or_404(MenuItem, item_id=item_id)
        cart = request.session.get('cart', {})
        try:
            qty = int(request.POST.get('quantity', 1))
        except ValueError:
            qty = -1
        if not 0 <= qty <= 10:
            messages.error(request, 'Quantity must be 0 to 10.')
        elif qty == 0:
            cart.pop(str(item_id), None)
        elif not item.available:
            messages.error(request, 'That item is sold out.')
        elif any(l['item'].cafe_id != item.cafe_id for l in cart_lines(cart)[0]):
            messages.error(request, 'One cafeteria per order. Empty your cart first.')
        else:
            cart[str(item_id)] = qty
            messages.success(request, 'Cart updated.')
        request.session['cart'] = cart
        return redirect('cart')


class Checkout(StudentView):
    def post(self, request):
        token = request.session.get('token')
        if not token or request.POST.get('token') != token:
            return redirect('my_orders')  # already placed
        cart = request.session.get('cart', {})
        try:
            clock = datetime.strptime(request.POST.get('pickup', ''), '%H:%M').time()
        except ValueError:
            clock = None
        now = timezone.now()
        pickup = clock and datetime.combine(now.date(), clock)
        if not pickup or pickup < now + timedelta(minutes=10):
            messages.error(request, 'Pick a time today, at least 10 minutes from now.')
            return redirect('cart')
        with transaction.atomic():
            lines, total = cart_lines(cart)
            if (not lines or len(lines) != len(cart)
                    or not all(l['item'].available for l in lines)):
                messages.error(request, 'Your cart is empty or an item is unavailable.')
                return redirect('cart')
            order, created = Order.objects.get_or_create(token=token, defaults={
                'student': request.user, 'cafe_id': lines[0]['item'].cafe_id,
                'pickup_time': pickup, 'total': total})
            if created:
                OrderItem.objects.bulk_create([OrderItem(
                    order=order, item=l['item'], item_name=l['item'].name,
                    unit_price=l['item'].price, quantity=l['qty']) for l in lines])
        del request.session['cart'], request.session['token']
        messages.success(request, f'Order #{order.order_id} placed. Cash on pickup.')
        return redirect('my_orders')


class MyOrders(StudentView):
    def get(self, request):
        orders = (Order.objects.filter(student=request.user)
                  .select_related('cafe').prefetch_related('lines')
                  .order_by('-created_at'))
        return render(request, 'orders/my_orders.html', {'orders': orders})


class OrderStatus(StudentView):
    def get(self, request, order_id):
        order = get_object_or_404(Order, order_id=order_id, student=request.user)
        return JsonResponse({'status': order.status,
                             'label': order.get_status_display()})


class CancelOrder(StudentView):
    def post(self, request, order_id):
        with transaction.atomic():
            order = get_object_or_404(Order.objects.select_for_update(),
                                      order_id=order_id, student=request.user)
            if order.status == Status.PENDING:
                order.status = Status.CANCELLED
                order.save(update_fields=['status'])
                messages.success(request, 'Order cancelled.')
            else:
                messages.error(request, 'Only pending orders can be cancelled.')
        return redirect('my_orders')


class OwnerOrders(OwnerView):
    def get(self, request):
        orders = (Order.objects.filter(cafe__owner=request.user)
                  .select_related('student').prefetch_related('lines')
                  .order_by('-created_at'))
        return render(request, 'orders/owner_orders.html', {'orders': orders})


class OwnerOrderAction(OwnerView):
    def post(self, request, order_id):
        action = request.POST.get('action')
        with transaction.atomic():
            order = Order.objects.select_for_update().filter(order_id=order_id).first()
            if order is None or order.cafe.owner_id != request.user.pk:
                raise Http404
            # the button sends the status the owner saw, so a double click cannot skip a step
            if action == 'next' and request.POST.get('from') == order.status and order.status in NEXT:
                order.status = NEXT[order.status]
            elif action == 'cancel' and order.status == Status.PENDING:
                order.status = Status.CANCELLED
            else:
                messages.error(request, 'That change is not allowed.')
                return redirect('owner_orders')
            order.save(update_fields=['status'])
        return redirect('owner_orders')
