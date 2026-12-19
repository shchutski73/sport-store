from rest_framework import serializers
from .models import UserProfile, Contact, Product, Cart, CartItem, Category, ProductSpecification, ProductImage, Order, OrderItem, PaymentCard, Review

class UserProfileSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = UserProfile
        fields = ['patronymic', 'phone', 'birth_date', 'city', 'address', 'avatar']

class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = ['name', 'email', 'message']

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description']

class ProductSpecificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductSpecification
        fields = ['name', 'value']

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image_url', 'order']

class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    specifications = ProductSpecificationSerializer(many=True, read_only=True)
    images = serializers.SerializerMethodField()
    image_urls = serializers.ListField(
        child=serializers.URLField(), write_only=True, required=False
    )
    reviews = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ['id', 'name', 'slug', 'description', 'price', 'image_url', 'images', 'image_urls', 'category', 'category_id', 'in_stock', 'specifications', 'reviews', 'average_rating', 'created_at']

    def get_images(self, obj):
        # Первое изображение — основное (image_url), затем дополнительные
        urls = []
        if obj.image_url:
            urls.append(obj.image_url)
        try:
            urls.extend([img.image_url for img in obj.images.all()])
        except Exception:
            pass
        return urls

    def _save_images(self, product, image_urls):
        """Сохраняет список изображений: первое идёт в image_url, остальные — в ProductImage"""
        ProductImage.objects.filter(product=product).delete()
        if not image_urls:
            return
        urls = [u for u in image_urls if u]
        if not urls:
            return
        product.image_url = urls[0]
        product.save(update_fields=['image_url'])
        for order, url in enumerate(urls[1:]):
            ProductImage.objects.create(product=product, image_url=url, order=order)

    def create(self, validated_data):
        image_urls = validated_data.pop('image_urls', None)
        product = super().create(validated_data)
        if image_urls:
            self._save_images(product, image_urls)
        return product

    def update(self, instance, validated_data):
        image_urls = validated_data.pop('image_urls', None)
        product = super().update(instance, validated_data)
        if image_urls is not None:
            self._save_images(product, image_urls)
        return product
    
    def get_reviews(self, obj):
        try:
            reviews = obj.reviews.all()[:10]  # Ограничиваем количество отзывов для списка
            return ReviewSerializer(reviews, many=True).data
        except Exception:
            return []
    
    def get_average_rating(self, obj):
        try:
            reviews = obj.reviews.all()
            if reviews.exists():
                return round(sum(review.rating for review in reviews) / reviews.count(), 1)
        except Exception:
            pass
        return None

class CartItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    total_price = serializers.ReadOnlyField()

    class Meta:
        model = CartItem
        fields = ['id', 'product', 'quantity', 'total_price']

class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True, source='items.all')

    class Meta:
        model = Cart
        fields = ['id', 'user', 'items', 'created_at']

class OrderItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    total_price = serializers.ReadOnlyField()

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'quantity', 'price', 'total_price']

class PaymentCardSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentCard
        fields = ['id', 'card_number', 'card_holder_name', 'expiry_month', 'expiry_year', 'is_default', 'created_at']
        read_only_fields = ['created_at']

class PaymentCardCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentCard
        fields = ['card_number', 'card_holder_name', 'expiry_month', 'expiry_year', 'is_default']

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    total_items = serializers.ReadOnlyField()
    payment_card = PaymentCardSerializer(read_only=True)
    payment_card_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = Order
        fields = ['id', 'user', 'status', 'total_price', 'total_items', 'payment_method', 'payment_card', 'payment_card_id', 'first_name', 'last_name', 'email', 'phone', 'address', 'city', 'postal_code', 'notes', 'items', 'created_at', 'updated_at']
        read_only_fields = ['user', 'status', 'total_price', 'created_at', 'updated_at']

class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    
    class Meta:
        model = Review
        fields = ['id', 'user', 'rating', 'comment', 'created_at', 'updated_at']
        read_only_fields = ['user', 'created_at', 'updated_at']
    
    def get_user(self, obj):
        return {
            'id': obj.user.id,
            'username': obj.user.username,
        }