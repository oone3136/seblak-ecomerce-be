from django.contrib import admin
from django.urls import path
# Langsung dari nama app (api)
from api.views import LoginView, LogoutView, RegisterView, UpdateProfileView, ChangePasswordView, ProductListView, ProductDetailView, CreateOrderView, CustomerOrderListView, OrderDetailView, AdminOrderListView, UpdateOrderStatusView, VerifyPaymentView, GetPaymentInfoView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Endpoint Autentikasi
    path('api/auth/register/', RegisterView.as_view(), name='register'),
    path('api/auth/login/', LoginView.as_view(), name='login'),
    path('api/auth/logout/', LogoutView.as_view(), name='logout'),
    path('api/auth/profile/', UpdateProfileView.as_view(), name='update-profile'),
    path('api/auth/change-password/', ChangePasswordView.as_view(), name='change-password'),

    path('api/products/', ProductListView.as_view(), name='product-list'),
    path('api/products/<uuid:id>/', ProductDetailView.as_view(), name='product-detail'),
    path('api/orders/', CreateOrderView.as_view(), name='create-order'),

    # Order Customer
    path('api/orders/', CustomerOrderListView.as_view(), name='customer-orders'),
    path('api/orders/<uuid:id>/', OrderDetailView.as_view(), name='order-detail'),
    
    # Order Admin/Staff
    path('api/orders/admin/all/', AdminOrderListView.as_view(), name='admin-orders-all'),
    path('api/orders/<uuid:id>/status/', UpdateOrderStatusView.as_view(), name='update-order-status'),

    path('api/payments/verify/', VerifyPaymentView.as_view(), name='verify-payment'),
    path('api/payments/order/<uuid:order_id>/', GetPaymentInfoView.as_view(), name='get-payment-info'),
]