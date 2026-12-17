from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

from cafes import views_admin, views_orders, views_owner, views_public, views_student
from accounts import views as account_views


urlpatterns = [
    path('', views_public.home, name='home'),
    path('search/', views_public.search, name='search'),
    path('cafeteria/<int:cafe_id>/', views_public.cafeteria_detail, name='cafeteria_detail'),
    path('item/<int:item_id>/', views_public.item_detail, name='item_detail'),
    path('login/', account_views.LoginView.as_view(), name='login'),
    path('signup/', account_views.SignupView.as_view(), name='signup'),
    path('logout/', account_views.LogoutView.as_view(), name='logout'),
    path('student/reviews/', views_student.MyReviews.as_view(), name='student_reviews'),
    path('student/review/<int:item_id>/', views_student.ReviewForm.as_view(), name='student_review_form'),
    path('student/review/add/', views_student.ReviewSave.as_view(), name='student_review_add'),
    path('student/review/delete/', views_student.ReviewDelete.as_view(), name='student_review_delete'),
    path('owner/', views_owner.OwnerDashboard.as_view(), name='owner_dashboard'),
    path('owner/cafe/edit/', views_owner.CafeEdit.as_view(), name='owner_cafe_edit'),
    path('owner/menu/', views_owner.MenuList.as_view(), name='owner_menu'),
    path('owner/menu/add/', views_owner.MenuForm.as_view(), name='owner_menu_add'),
    path('owner/menu/<int:item_id>/edit/', views_owner.MenuForm.as_view(), name='owner_menu_edit'),
    path('owner/menu/delete/', views_owner.MenuDelete.as_view(), name='owner_menu_delete'),
    path('owner/menu/toggle/', views_owner.MenuToggle.as_view(), name='owner_menu_toggle'),
    path('owner/reviews/', views_owner.OwnerReviews.as_view(), name='owner_reviews'),
    path('cart/', views_orders.Cart.as_view(), name='cart'),
    path('cart/<int:item_id>/', views_orders.CartUpdate.as_view(), name='cart_update'),
    path('checkout/', views_orders.Checkout.as_view(), name='checkout'),
    path('orders/', views_orders.MyOrders.as_view(), name='my_orders'),
    path('orders/<int:order_id>/status/', views_orders.OrderStatus.as_view(), name='order_status'),
    path('orders/<int:order_id>/cancel/', views_orders.CancelOrder.as_view(), name='order_cancel'),
    path('owner/orders/', views_orders.OwnerOrders.as_view(), name='owner_orders'),
    path('owner/orders/<int:order_id>/', views_orders.OwnerOrderAction.as_view(), name='owner_order_action'),
    path('admin/', views_admin.AdminDashboard.as_view(), name='admin_dashboard'),
    path('admin/cafeterias/', views_admin.AdminCafeterias.as_view(), name='admin_cafeterias'),
    path('admin/owners/', views_admin.AdminOwners.as_view(), name='admin_owners'),
    path('admin/reviews/', views_admin.AdminReviews.as_view(), name='admin_reviews'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
