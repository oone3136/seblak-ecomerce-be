from rest_framework import serializers
from .models import OrderItems, Orders, PaymentInfos, Products, Users
from django.contrib.auth.hashers import make_password
import re

# ==========================================
# 1. USER & AUTH SERIALIZERS
# ==========================================

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = Users
        fields = ['id', 'email', 'full_name', 'phone', 'role', 'is_active']

class RegisterSerializer(serializers.ModelSerializer):
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = Users
        fields = ['id', 'email', 'full_name', 'phone', 'password_hash', 'confirm_password', 'role', 'is_active']
        extra_kwargs = {
            'password_hash': {'write_only': True},
            'role': {'read_only': True},
            'is_active': {'read_only': True}
        }

    def validate_email(self, value):
        if Users.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email sudah terdaftar.")
        return value

    def validate_password_hash(self, value):
        if len(value) < 6 or not re.search(r'[A-Za-z0-9]', value):
            raise serializers.ValidationError("Password minimal 6 karakter dan alfanumerik.")
        return value

    def validate(self, data):
        if data['password_hash'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "Password tidak cocok."})
        return data

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        validated_data['password_hash'] = make_password(validated_data['password_hash'])
        return super().create(validated_data)

class UpdateProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Users
        fields = ['full_name', 'phone', 'email']
        extra_kwargs = {
            'full_name': {'min_length': 3, 'required': False},
            'email': {'required': False},
            'phone': {'required': False}
        }

    def validate_email(self, value):
        user = self.context['request'].user
        if Users.objects.exclude(id=user.id).filter(email=value).exists():
            raise serializers.ValidationError("Email sudah terdaftar.")
        return value

class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, min_length=6)
    confirm_password = serializers.CharField(required=True)

    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "Konfirmasi password tidak cocok."})
        if data['current_password'] == data['new_password']:
            raise serializers.ValidationError({"new_password": "Password baru tidak boleh sama dengan password lama."})
        return data

# ==========================================
# 2. PRODUCT SERIALIZERS
# ==========================================

class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')

    class Meta:
        model = Products
        fields = [
            'id', 'name', 'description', 'price', 
            'category', 'category_name', 'image_url', 
            'is_available', 'stock'
        ]

# ==========================================
# 3. PAYMENT SERIALIZERS (Diletakkan SEBELUM Order)
# ==========================================

class PaymentInfoSerializer(serializers.ModelSerializer):
    verified_by_name = serializers.ReadOnlyField(source='verified_by.full_name')

    class Meta:
        model = PaymentInfos
        fields = [
            'id', 'order', 'bank_name', 'account_number', 
            'payment_proof_url', 'verified_by', 'verified_by_name', 
            'verified_at', 'created_at'
        ]

# ==========================================
# 4. ORDER SERIALIZERS
# ==========================================

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source='product.name')

    class Meta:
        model = OrderItems
        fields = ['product', 'product_name', 'quantity', 'price_at_purchase']

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Orders
        fields = [
            'id', 'user', 'total_amount', 'phone', 'address', 
            'notes', 'status', 'payment_status', 'payment_method', 
            'items', 'created_at'
        ]

class OrderSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Orders
        fields = ['id', 'total_amount', 'status', 'payment_status', 'payment_method', 'created_at']

class AdminOrderSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True) 
    items = OrderItemSerializer(many=True, read_only=True)
    # PaymentInfoSerializer sekarang sudah dikenali karena sudah ada di atas
    payment_info = PaymentInfoSerializer(read_only=True)

    class Meta:
        model = Orders
        fields = [
            'id', 'user', 'total_amount', 'status', 'payment_status', 
            'payment_method', 'phone', 'address', 'notes', 'items', 
            'payment_info', 'created_at', 'updated_at'
        ]