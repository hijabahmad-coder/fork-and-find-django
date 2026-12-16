from django.views import View


class _StubView(View):
    def get(self, request, *args, **kwargs):
        from django.http import HttpResponse
        return HttpResponse('Temporary admin page.')

    def post(self, request, *args, **kwargs):
        from django.http import HttpResponse
        return HttpResponse('Temporary admin action.')


class AdminDashboard(_StubView):
    pass


class AdminCafeterias(_StubView):
    pass


class AdminOwners(_StubView):
    pass


class AdminReviews(_StubView):
    pass
