from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F
from django.db.models.functions import Round
from django.http import HttpResponseBadRequest, HttpResponseForbidden, HttpResponseNotFound
from django.shortcuts import redirect, render
from django.views import View

from accounts.mixins import RoleRequiredMixin

from .forms_owner import CAFE_DAY_OPTIONS, CafeEditForm, MenuItemForm, positive_id
from .models import Cafeteria, MenuItem, Review
from .uploads import delete_uploaded_image, save_uploaded_image, validate_uploaded_image


class OwnerView(RoleRequiredMixin):
    required_role = 'owner'

    def get_cafe(self):
        return Cafeteria.objects.filter(owner=self.request.user).first()

    def no_cafe(self):
        messages.error(self.request, 'No cafeteria is assigned to your account.')
        return redirect('owner_dashboard')


class OwnerDashboard(OwnerView, View):
    def get(self, request):
        cafe = self.get_cafe()
        context = {'cafe': cafe}
        if cafe is not None:
            context.update({
                'menu_count': MenuItem.objects.filter(cafe=cafe).count(),
                'review_count': Review.objects.filter(item__cafe=cafe).count(),
                'recent_reviews': (
                    Review.objects.filter(item__cafe=cafe)
                    .select_related('item', 'user')
                    .order_by('-date')[:2]
                ),
            })
        return render(request, 'owner/dashboard.html', context)


class CafeEdit(OwnerView, View):
    def get(self, request):
        cafe = self.get_cafe()
        if cafe is None:
            return self.no_cafe()

        form = CafeEditForm(initial={
            'name': cafe.name,
            'department': cafe.department,
            'location': cafe.location,
            'timings': cafe.timings,
            'days': cafe.days or '',
            'description': cafe.description or '',
        })
        return self.render_page(request, cafe, form)

    def post(self, request):
        cafe = self.get_cafe()
        if cafe is None:
            return self.no_cafe()

        form = CafeEditForm(request.POST)
        if not form.is_valid():
            return self.render_page(request, cafe, form)

        image = request.FILES.get('image')
        try:
            extension = validate_uploaded_image(image)
        except ValidationError as error:
            form.add_error(None, error)
            return self.render_page(request, cafe, form)

        if image is None and not cafe.image:
            form.add_error(None, 'A cafeteria image is required.')
            return self.render_page(request, cafe, form)

        new_image = None
        if image is not None:
            try:
                new_image = save_uploaded_image(image, extension)
            except ValidationError as error:
                form.add_error(None, error)
                return self.render_page(request, cafe, form)

        values = {
            'name': form.cleaned_data['name'],
            'department': form.cleaned_data['department'],
            'location': form.cleaned_data['location'],
            'timings': form.cleaned_data['timings'],
            'days': form.cleaned_data['days'] or None,
            'description': form.cleaned_data['description'] or None,
        }
        if new_image is not None:
            values['image'] = new_image

        updated = False
        try:
            updated = Cafeteria.objects.filter(
                cafe_id=cafe.cafe_id,
                owner=request.user,
            ).update(**values)
        finally:
            if new_image is not None and not updated:
                delete_uploaded_image(new_image)

        if not updated:
            return HttpResponseForbidden('403 Forbidden: access denied.')
        if new_image is not None:
            delete_uploaded_image(cafe.image.name if cafe.image else None)

        messages.success(request, 'Cafeteria info updated.')
        return redirect('owner_dashboard')

    @staticmethod
    def render_page(request, cafe, form):
        return render(request, 'owner/cafe_edit.html', {
            'cafe': cafe,
            'form': form,
            'days_options': CAFE_DAY_OPTIONS,
        })


class MenuList(OwnerView, View):
    def get(self, request):
        cafe = self.get_cafe()
        if cafe is None:
            return self.no_cafe()

        items = (
            MenuItem.objects.filter(cafe=cafe)
            .annotate(
                avg_rating=Round(Avg('reviews__rating'), 1),
                review_count=Count('reviews'),
            )
            .order_by('category', 'name')
        )
        return render(request, 'owner/menu.html', {
            'cafe': cafe,
            'items': items,
            'item_count': items.count(),
        })


class MenuForm(OwnerView, View):
    def get(self, request, item_id=None):
        cafe = self.get_cafe()
        if cafe is None:
            return self.no_cafe()

        item = None
        initial = None
        if item_id is not None:
            item = MenuItem.objects.filter(item_id=item_id).first()
            if item is None:
                return HttpResponseNotFound('Menu item not found.')
            if item.cafe_id != cafe.cafe_id:
                return HttpResponseForbidden('403 Forbidden: access denied.')
            initial = {
                'name': item.name,
                'price': item.price,
                'category': item.category,
                'description': item.description or '',
            }

        return self.render_page(request, cafe, MenuItemForm(initial=initial), item)

    def post(self, request, item_id=None):
        cafe = self.get_cafe()
        if cafe is None:
            return self.no_cafe()

        item = None
        if item_id is not None:
            item = MenuItem.objects.filter(item_id=item_id).first()
            if item is None:
                return HttpResponseNotFound('Menu item not found.')
            if item.cafe_id != cafe.cafe_id:
                return HttpResponseForbidden('403 Forbidden: access denied.')

        form = MenuItemForm(request.POST)
        if not form.is_valid():
            return self.render_page(request, cafe, form, item)

        image = request.FILES.get('image')
        try:
            extension = validate_uploaded_image(image)
        except ValidationError as error:
            form.add_error(None, error)
            return self.render_page(request, cafe, form, item)

        if image is None and (item is None or not item.image):
            form.add_error(None, 'A food image is required.')
            return self.render_page(request, cafe, form, item)

        new_image = None
        if image is not None:
            try:
                new_image = save_uploaded_image(image, extension)
            except ValidationError as error:
                form.add_error(None, error)
                return self.render_page(request, cafe, form, item)

        values = {
            'name': form.cleaned_data['name'],
            'price': form.cleaned_data['price'],
            'category': form.cleaned_data['category'],
            'description': form.cleaned_data['description'] or None,
        }
        if new_image is not None:
            values['image'] = new_image

        saved = False
        try:
            try:
                with transaction.atomic():
                    if item is None:
                        MenuItem.objects.create(cafe=cafe, **values)
                    else:
                        updated = MenuItem.objects.filter(
                            item_id=item.item_id,
                            cafe=cafe,
                        ).update(**values)
                        if not updated:
                            return HttpResponseForbidden(
                                '403 Forbidden: access denied.',
                            )
                saved = True
            except IntegrityError:
                duplicates = MenuItem.objects.filter(
                    cafe=cafe,
                    name=form.cleaned_data['name'],
                )
                if item is not None:
                    duplicates = duplicates.exclude(item_id=item.item_id)
                if duplicates.exists():
                    form.add_error(
                        None,
                        'You already have an item with that name.',
                    )
                    return self.render_page(request, cafe, form, item)
                raise
        finally:
            if new_image is not None and not saved:
                delete_uploaded_image(new_image)

        if new_image is not None and item is not None:
            delete_uploaded_image(item.image.name if item.image else None)

        messages.success(request, 'Item added.' if item is None else 'Item updated.')
        return redirect('owner_menu')

    @staticmethod
    def render_page(request, cafe, form, item):
        return render(request, 'owner/menu_form.html', {
            'cafe': cafe,
            'form': form,
            'item': item,
        })


class MenuDelete(OwnerView, View):
    http_method_names = ['post', 'options']

    def post(self, request):
        item_id = positive_id(request.POST.get('item_id'))
        cafe = self.get_cafe()
        if item_id is None or cafe is None:
            return HttpResponseBadRequest('Bad request.')

        item = MenuItem.objects.filter(item_id=item_id).only('cafe_id').first()
        if item is None:
            messages.error(request, 'Item not found.')
            return redirect('owner_menu')
        if item.cafe_id != cafe.cafe_id:
            return HttpResponseForbidden('403 Forbidden: access denied.')

        deleted, _ = MenuItem.objects.filter(
            item_id=item_id,
            cafe=cafe,
        ).delete()
        if deleted:
            messages.success(request, 'Item deleted.')
        else:
            messages.error(request, 'Item not found.')
        return redirect('owner_menu')


class MenuToggle(OwnerView, View):
    http_method_names = ['post', 'options']

    def post(self, request):
        item_id = positive_id(request.POST.get('item_id'))
        cafe = self.get_cafe()
        if item_id is None or cafe is None:
            return HttpResponseBadRequest('Bad request.')

        item = MenuItem.objects.filter(item_id=item_id).only('cafe_id').first()
        if item is None:
            messages.error(request, 'Item not found.')
            return redirect('owner_menu')
        if item.cafe_id != cafe.cafe_id:
            return HttpResponseForbidden('403 Forbidden: access denied.')

        updated = MenuItem.objects.filter(
            item_id=item_id,
            cafe=cafe,
        ).update(available=~F('available'))
        if updated:
            messages.success(request, 'Availability updated.')
        else:
            messages.error(request, 'Item not found.')
        return redirect('owner_menu')


class OwnerReviews(OwnerView, View):
    def get(self, request):
        cafe = self.get_cafe()
        if cafe is None:
            return self.no_cafe()

        reviews = (
            Review.objects.filter(item__cafe=cafe)
            .select_related('item', 'user')
            .order_by('-date')
        )
        return render(request, 'owner/reviews.html', {
            'cafe': cafe,
            'reviews': reviews,
        })
