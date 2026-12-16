from django.views import View


class _StubView(View):
    def get(self, request, *args, **kwargs):
        from django.http import HttpResponse
        return HttpResponse('Temporary owner page.')

    def post(self, request, *args, **kwargs):
        from django.http import HttpResponse
        return HttpResponse('Temporary owner action.')


class OwnerDashboard(_StubView):
    pass


class CafeEdit(_StubView):
    pass


class MenuList(_StubView):
    pass


class MenuForm(_StubView):
    pass


class MenuDelete(_StubView):
    pass


class MenuToggle(_StubView):
    pass


class OwnerReviews(_StubView):
    pass
