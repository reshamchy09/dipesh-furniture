from datetime import timedelta
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from imagekit.models import ImageSpecField
from imagekit.processors import ResizeToFill
from ckeditor.fields import RichTextField
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    image = models.ImageField(upload_to='categories/', blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

class Product(models.Model):
    DELIVERY_CHOICES = [
        ('free', 'Free Delivery'),
        ('paid', 'Paid Delivery'),
    ]
    
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    description = RichTextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    stock = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    delivery_type = models.CharField(max_length=10, choices=DELIVERY_CHOICES, default='free')
    delivery_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('product_detail', kwargs={'slug': self.slug})

    @property
    def get_price(self):
        return self.discount_price if self.discount_price else self.price

from django.core.exceptions import ValidationError

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/images/', blank=True, null=True)

    video = models.FileField(upload_to='products/videos/', blank=True, null=True)

    thumbnail = ImageSpecField(
        source='image',
        processors=[ResizeToFill(300, 300)],
        format='JPEG',
        options={'quality': 80}
    )

    alt_text = models.CharField(max_length=100, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.product.name} Media"

    def clean(self):
        # allow only ONE video per product
        if self.video:
            exists = ProductImage.objects.filter(
                product=self.product,
                video__isnull=False
            ).exclude(id=self.id)

            if exists.exists():
                raise ValidationError("Only one video allowed per product")

    def save(self, *args, **kwargs):
        self.clean()  # ensure validation runs
        super().save(*args, **kwargs)

    @property
    def is_video(self):
        return bool(self.video)

    @property
    def is_image(self):
        return bool(self.image)
    

class HeroSlide(models.Model):
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    image = models.ImageField(upload_to='hero_slides/')
    link_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title

class ShopLocation(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField()
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    iframe_url = models.URLField(blank=True, help_text="URL for embedded map (e.g., Google Maps iframe src)")
    is_active = models.BooleanField(default=True)
    working_hours = models.TextField(blank=True)

    def __str__(self):
        return self.name

class Testimonial(models.Model):
    name = models.CharField(max_length=100)
    position = models.CharField(max_length=100, blank=True)
    image = models.ImageField(upload_to='testimonials/', blank=True)
    content = models.TextField()
    rating = models.PositiveIntegerField(default=5, choices=[(i, i) for i in range(1, 6)])
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.rating} stars"

class FAQ(models.Model):
    question = models.CharField(max_length=300)
    answer = RichTextField()
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.question

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    def get_total_price(self):
        return self.quantity * self.product.get_price
    

class DeliveryLocation(models.Model):
    name = models.CharField(max_length=100)
    delivery_charge = models.DecimalField(max_digits=10, decimal_places=2)
    # ✅ NEW FIELD (ENABLE / DISABLE)
    is_active = models.BooleanField(default=True)
    def __str__(self):
        return f"{self.name} - Rs{self.delivery_charge}"
    
    

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')  # ✅ FIXED
    order_number = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=50)
    postal_code = models.CharField(max_length=10)
        # ✅ NEW LOCATION FIELDS
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    delivery_location = models.ForeignKey(DeliveryLocation,on_delete=models.SET_NULL,null=True,blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order {self.order_number}"
    
    def get_delivery_charge(self):
        if self.delivery_location:
            return Decimal(
                getattr(self.delivery_location, "delivery_charge", 0)  # FIXED HERE
            )
        return Decimal(0)

    def get_subtotal(self):
        return Decimal(self.total_amount) + self.get_delivery_charge()

    def get_vat(self, rate=Decimal("0.13")):
        return self.get_subtotal() * rate

    def get_grand_total(self):
        return self.get_subtotal() + self.get_vat()
    
    @staticmethod
    def today_sales():
        today = timezone.now().date()
        return Order.objects.filter(created_at__date=today).count()

    @staticmethod
    def yesterday_sales():
        yesterday = timezone.now().date() - timedelta(days=1)
        return Order.objects.filter(created_at__date=yesterday).count()
    


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def get_total_price(self):
        return self.quantity * self.price
    


class Delivery(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='delivery')
    tracking_id = models.CharField(max_length=50, unique=True)
    delivery_person = models.CharField(max_length=100, blank=True)
    delivered_at = models.DateTimeField(blank=True, null=True)
    is_delivered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Delivery {self.tracking_id}"
    

    

class CustomDesign(models.Model):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    furniture_type = models.CharField(max_length=50)
    size = models.CharField(max_length=100)
    budget = models.IntegerField()
    description = models.TextField()
    image = models.ImageField(upload_to='custom_design/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name