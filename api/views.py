from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.contrib.auth.hashers import check_password, make_password
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator
from django.utils import timezone

# Import Model
from .models import Orders, OrderItems, PaymentInfos, Products, Users

# Import Serializer
from .serializers import (
    UserSerializer, UpdateProfileSerializer, ChangePasswordSerializer, 
    ProductSerializer, OrderSerializer, OrderItemSerializer, 
    OrderSummarySerializer, AdminOrderSerializer, PaymentInfoSerializer,
    RegisterSerializer
)

def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user) # Gunakan for_user agar lebih simpel
    refresh['user_id'] = str(user.id)
    refresh['email'] = user.email
    refresh['role'] = user.role
    
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }
class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            tokens = get_tokens_for_user(user)
            return Response({
                "user": UserSerializer(user).data, # Diperbaiki
                "token": tokens['access'],
                "message": "Registration successful"
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        
        try:
            user = Users.objects.get(email=email)
        except Users.DoesNotExist:
            return Response({"detail": "Email atau password salah"}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return Response({"detail": "Akun tidak aktif"}, status=status.HTTP_403_FORBIDDEN)

        if check_password(password, user.password_hash):
            tokens = get_tokens_for_user(user)
            return Response({
                "user": UserSerializer(user).data, # Diperbaiki
                "token": tokens['access'],
                "expires_in": 604800
            }, status=status.HTTP_200_OK)
        
        return Response({"detail": "Email atau password salah"}, status=status.HTTP_401_UNAUTHORIZED)

class LogoutView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        return Response({"message": "Logout successful"}, status=status.HTTP_200_OK)

class UpdateProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request):
        user = request.user
        serializer = UpdateProfileSerializer(user, data=request.data, context={'request': request}, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                "user": UserSerializer(user).data, # Diperbaiki
                "message": "Profile updated successfully"
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        serializer = ChangePasswordSerializer(data=request.data)
        if serializer.is_valid():
            if not check_password(serializer.validated_data['current_password'], user.password_hash):
                return Response({"detail": "Current password salah"}, status=status.HTTP_401_UNAUTHORIZED)
            
            user.password_hash = make_password(serializer.validated_data['new_password'])
            user.save()
            return Response({"message": "Password changed successfully"}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
    
class ProductListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        category_id = request.query_params.get('category_id')
        is_available = request.query_params.get('is_available')
        search = request.query_params.get('search')
        page_number = request.query_params.get('page', 1)
        limit = min(int(request.query_params.get('limit', 20)), 100)

        products = Products.objects.all().order_by('-created_at')

        if category_id:
            products = products.filter(category_id=category_id)
        if is_available:
            products = products.filter(is_available=is_available.lower() == 'true')
        if search:
            products = products.filter(Q(name__icontains=search) | Q(description__icontains=search))

        paginator = Paginator(products, limit)
        page_obj = paginator.get_page(page_number)
        serializer = ProductSerializer(page_obj, many=True)

        return Response({
            "data": serializer.data,
            "pagination": {
                "page": page_obj.number,
                "limit": limit,
                "total": paginator.count,
                "total_pages": paginator.num_pages
            }
        })

class ProductDetailView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, id):
        try:
            product = Products.objects.get(id=id)
            serializer = ProductSerializer(product)
            return Response({"data": serializer.data})
        except Products.DoesNotExist:
            return Response({"detail": "Produk tidak ditemukan"}, status=status.HTTP_404_NOT_FOUND)
        
class CreateOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        data = request.data
        items_data = data.get('items', [])

        if not items_data:
            return Response({"detail": "Items cannot be empty"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                order = Orders.objects.create(
                    user=request.user,
                    total_amount=data['total_amount'],
                    phone=data['phone'],
                    address=data['address'],
                    notes=data.get('notes', ''),
                    payment_method=data['payment_method'],
                    status='pending',
                    payment_status='unpaid'
                )

                for item in items_data:
                    product = Products.objects.get(id=item['product_id'])
                    if product.stock < item['quantity']:
                        raise Exception(f"Stok {product.name} tidak mencukupi")

                    OrderItems.objects.create(
                        order=order,
                        product=product,
                        quantity=item['quantity'],
                        price_at_purchase=product.price
                    )
                    product.stock -= item['quantity']
                    product.save()

                serializer = OrderSerializer(order)
                return Response({
                    "data": serializer.data,
                    "message": "Order created successfully"
                }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

class CustomerOrderListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        status_filter = request.query_params.get('status')
        page_number = request.query_params.get('page', 1)
        limit = min(int(request.query_params.get('limit', 10)), 50)
        orders = Orders.objects.filter(user=request.user).order_by('-created_at')
        if status_filter:
            orders = orders.filter(status=status_filter)
        paginator = Paginator(orders, limit)
        page_obj = paginator.get_page(page_number)
        serializer = OrderSummarySerializer(page_obj, many=True)
        return Response({"data": serializer.data, "pagination": {"page": page_obj.number, "limit": limit, "total": paginator.count, "total_pages": paginator.num_pages}})

class OrderDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        try:
            if request.user.role in ['admin', 'staff']:
                order = Orders.objects.get(id=id)
            else:
                order = Orders.objects.get(id=id, user=request.user)
            serializer = OrderSerializer(order)
            return Response({"data": serializer.data})
        except Orders.DoesNotExist:
            return Response({"detail": "Pesanan tidak ditemukan"}, status=status.HTTP_404_NOT_FOUND)
        
class AdminOrderListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role not in ['admin', 'staff']:
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)

        status_filter = request.query_params.get('status')
        orders = Orders.objects.all().order_by('-created_at')
        if status_filter: orders = orders.filter(status=status_filter)

        paginator = Paginator(orders, 20)
        page_obj = paginator.get_page(request.query_params.get('page', 1))
        serializer = AdminOrderSerializer(page_obj, many=True)
        return Response({"data": serializer.data})

class UpdateOrderStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request, id):
        if request.user.role not in ['admin', 'staff']:
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        try:
            order = Orders.objects.get(id=id)
            new_status = request.data.get('status')
            order.status = new_status
            order.save()
            return Response({"message": "Order status updated successfully"})
        except Orders.DoesNotExist:
            return Response({"detail": "Pesanan tidak ditemukan"}, status=status.HTTP_404_NOT_FOUND)

class VerifyPaymentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role not in ['admin', 'staff']:
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            with transaction.atomic():
                order = Orders.objects.get(id=request.data.get('order_id'))
                payment_info, created = PaymentInfos.objects.update_or_create(
                    order=order,
                    defaults={
                        'bank_name': request.data.get('bank_name'),
                        'account_number': request.data.get('account_number'),
                        'verified_by': request.user,
                        'verified_at': timezone.now()
                    }
                )
                order.payment_status = 'paid'
                if order.status == 'pending': order.status = 'processing'
                order.save()
                return Response({"message": "Payment verified successfully"})
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

class GetPaymentInfoView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, order_id):
        try:
            payment = PaymentInfos.objects.get(order_id=order_id)
            if request.user.role not in ['admin', 'staff'] and payment.order.user != request.user:
                return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
            serializer = PaymentInfoSerializer(payment)
            return Response({"data": serializer.data})
        except PaymentInfos.DoesNotExist:
            return Response({"detail": "Data tidak ditemukan"}, status=status.HTTP_404_NOT_FOUND)