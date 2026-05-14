from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
from django.core.mail import send_mail, EmailMultiAlternatives

from dashboard.models import ShopSetting
from project import settings
from .models import *
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.shortcuts import render, redirect
import random
import string
from django.core.mail import EmailMultiAlternatives

def generate_order_number():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))

def home(request):
    hero_slides = HeroSlide.objects.filter(is_active=True)
    featured_products = Product.objects.filter(featured=True, is_available=True)[:6]
    categories = Category.objects.all()[:8]
    testimonials = Testimonial.objects.filter(is_active=True)[:3]
    faqs = FAQ.objects.filter(is_active=True)[:3]
    
    context = {
        'hero_slides': hero_slides,
        'featured_products': featured_products,
        'categories': categories,
        'testimonials': testimonials,
        'faqs': faqs,
    }
    return render(request, 'home.html', context)

from django.shortcuts import render, redirect
from .models import Testimonial

def testimonial_page(request):

    testimonials = Testimonial.objects.filter(is_active=True).order_by('-created_at')

    avg_rating = 0
    if testimonials.exists():
        avg_rating = round(sum(t.rating for t in testimonials) / testimonials.count(), 1)

    if request.method == "POST":
        Testimonial.objects.create(
            name=request.POST.get("name"),
            position=request.POST.get("position"),
            content=request.POST.get("content"),
            rating=request.POST.get("rating"),
            image=request.FILES.get("image")  # ✅ IMPORTANT
        )
        return redirect("testimonials")

    return render(request, "testimonials.html", {
        "testimonials": testimonials,
        "avg_rating": avg_rating
    })


def faq_page(request):
    faqs = FAQ.objects.filter(is_active=True).order_by('order')
    return render(request, "faq.html", {"faqs": faqs})

def product_list(request):
    products = Product.objects.filter(is_available=True)
    categories = Category.objects.all()
    
    # Search functionality
    query = request.GET.get('q')
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    
    # Category filter
    category_slug = request.GET.get('category')
    if category_slug:
        products = products.filter(category__slug=category_slug)
    
    # Price sorting
    sort = request.GET.get('sort')
    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    
    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    
    context = {
        'products': products,
        'categories': categories,
        'query': query,
        'selected_category': category_slug,
    }
    return render(request, 'product_list.html', context)

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_available=True)
    related_products = Product.objects.filter(
        category=product.category, is_available=True
    ).exclude(id=product.id)[:4]
    
    context = {
        'product': product,
        'related_products': related_products,
    }
    return render(request, 'product_detail.html', context)

@login_required
def add_to_cart(request):
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 1))

        product = get_object_or_404(Product, id=product_id)
        cart, created = Cart.objects.get_or_create(user=request.user)

        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity}
        )

        if not created:
            cart_item.quantity += quantity
            cart_item.save()

        # ✅ message only (no JSON)
        messages.success(request, f'{product.name} added to cart!')

        # 🔁 redirect back (IMPORTANT)
        return redirect(request.META.get('HTTP_REFERER', 'product_list'))

    return redirect('product_list')

@login_required
def cart_view(request):
    try:
        cart = Cart.objects.get(user=request.user)
        cart_items = cart.items.all()
    except Cart.DoesNotExist:
        cart_items = []
    
    total = sum(item.get_total_price() for item in cart_items)
    
    context = {
        'cart_items': cart_items,
        'total': total,
    }
    return render(request, 'cart.html', context)

@login_required
def update_cart(request):
    if request.method == 'POST':
        item_id = request.POST.get('item_id')
        quantity = int(request.POST.get('quantity'))

        cart_item = get_object_or_404(
            CartItem,
            id=item_id,
            cart__user=request.user
        )

        if quantity > 0:
            cart_item.quantity = quantity
            cart_item.save()
            messages.success(request, "Cart updated successfully!")
        else:
            cart_item.delete()
            messages.success(request, "Item removed from cart!")

        # 🔁 redirect back to cart page
        return redirect('cart_view')

    return redirect('cart_view')
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from decimal import Decimal

from .models import Cart, Order, OrderItem, DeliveryLocation


@login_required
def checkout(request):
    try:
        cart = Cart.objects.get(user=request.user)
        cart_items = cart.items.all()
    except Cart.DoesNotExist:
        messages.error(request, 'Your cart is empty!')
        return redirect('cart_view')

    if not cart_items.exists():
        messages.error(request, 'Your cart is empty!')
        return redirect('cart_view')

    # ======================
    # SAFE PRODUCT TOTAL
    # ======================
    total = sum(
    Decimal(item.get_total_price())
    for item in cart_items
)
    # ======================
    # DELIVERY LOCATIONS
    # ======================
    locations = DeliveryLocation.objects.filter(is_active=True)

    if request.method == 'POST':

        location_id = request.POST.get('delivery_location')

        if not location_id:
            messages.error(request, "Please select delivery location")
            return redirect('checkout')

        location = DeliveryLocation.objects.filter(
            id=location_id,
            is_active=True
        ).first()

        if not location:
            messages.error(request, "Invalid delivery location")
            return redirect('checkout')

        # ======================
        # MONEY CALCULATION
        # ======================
        delivery_charge = Decimal(location.delivery_charge)

        subtotal = total + delivery_charge

        # 13% TAX ONLY ON PRODUCTS
        vat = total * Decimal("0.13")

        final_total = subtotal + vat

        # ======================
        # CREATE ORDER
        # ======================
        order = Order.objects.create(
            user=request.user,
            order_number=generate_order_number(),
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'),
            email=request.POST.get('email'),
            phone=request.POST.get('phone'),
            address=request.POST.get('address'),
            city=request.POST.get('city'),
            postal_code=request.POST.get('postal_code'),

            total_amount=final_total,
            delivery_location=location,

            latitude=request.POST.get('latitude') or None,
            longitude=request.POST.get('longitude') or None,
        )

        # ======================
        # ORDER ITEMS
        # ======================
        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,

                # SAFE FIX (IMPORTANT)
                price=Decimal(item.product.get_price) if not callable(item.product.get_price)
                else Decimal(item.product.get_price())
            )

        # clear cart
        cart.delete()

        messages.success(
            request,
            f'Order {order.order_number} placed successfully!'
        )

        return redirect('order_success', order_number=order.order_number)

    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'total': total,
        'locations': locations
    })

def order_success(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    items = order.items.all()
    shop = ShopSetting.objects.first()  # 👈 GET SHOP INFO
   
    product_rows = ""
    for item in items:
        product_rows += f"""
        <tr>
            <td style="padding:8px;border:1px solid #ddd;">
                {item.product.name}
            </td>
            <td style="padding:8px;border:1px solid #ddd;text-align:center;">
                {item.quantity}
            </td>
            <td style="padding:8px;border:1px solid #ddd;text-align:right;">
                Rs {item.price}
            </td>
        </tr>
        """

    # =========================
    # 📧 ADMIN EMAIL
    # =========================
    admin_html = f"""
    <html>
    <body style="font-family:Arial;background:#f4f4f4;padding:20px;">
        <div style="max-width:650px;margin:auto;background:#fff;padding:20px;border-radius:10px;">

            <h2>🛒 New Order Received</h2>

            <p><b>Order:</b> {order.order_number}</p>
            <p><b>Customer:</b> {order.user.username}</p>
            <p><b>Email:</b> {order.user.email}</p>
            <p><b>Total:</b> Rs {order.total_amount}</p>

            <hr>

            <h3>Products</h3>

            <table style="width:100%;border-collapse:collapse;">
                <tr style="background:#2c3e50;color:white;">
                    <th>Product</th>
                    <th>Qty</th>
                    <th>Price</th>
                </tr>
                {product_rows}
            </table>

            <hr>

            <p><b>Address:</b> {order.address}</p>
            <p><b>Phone:</b> {order.phone}</p>

        </div>
    </body>
    </html>
    """

    admin_email = EmailMultiAlternatives(
        subject=f"New Order - {order.order_number}",
        body="New order received",
        from_email="yourgmail@gmail.com",
        to=["reshamchy2004@gmail.com"]
    )
    admin_email.attach_alternative(admin_html, "text/html")
    admin_email.send()

    # =========================
    # 📧 USER EMAIL (FIXED INDENTATION)
    # =========================
    user_html = f"""
    <html>
    <body style="font-family:Arial;background:#f4f4f4;padding:20px;">

        <div style="max-width:650px;margin:auto;background:#fff;padding:20px;border-radius:10px;">

            <h2 style="color:#2c3e50;">🎉 Order Confirmed</h2>

            <p>Hi <b>{order.user.username}</b>,</p>

            <p>Your order <b>{order.order_number}</b> has been placed successfully.</p>

            <p><b>Total Amount:</b> Rs {order.total_amount}</p>

            <hr>

            <h3>🛒 Your Products</h3>

            <table style="width:100%;border-collapse:collapse;">
                <tr style="background:#2c3e50;color:white;">
                    <th>Product</th>
                    <th>Qty</th>
                    <th>Price</th>
                </tr>

                {product_rows}
            </table>

            <hr>

            <p><b>Address:</b> {order.address}</p>
            <p><b>Phone:</b> {order.phone}</p>

            <p style="margin-top:20px;color:#777;font-size:12px;">
                Thank you for shopping with us 🪑
            </p>

        </div>

    </body>
    </html>
    """

    user_email = EmailMultiAlternatives(
        subject="Your Order Confirmation 🎉",
        body="Order confirmed",
        from_email="yourgmail@gmail.com",
        to=[order.user.email]
    )
    user_email.attach_alternative(user_html, "text/html")
    user_email.send()

    return render(request, 'order_success.html', {'order': order, 'shop': shop})



def shop_locations(request):
    locations = ShopLocation.objects.filter(is_active=True)
    return render(request, 'locations.html', {'locations': locations})

@login_required
def order_history(request):
    orders = request.user.orders.all().order_by('-created_at')
    return render(request, 'order_history.html', {'orders': orders})

@login_required
def order_detail(request, order_number):
    order = get_object_or_404(
        Order,
        order_number=order_number,
        user=request.user
    )

    order_items = order.items.all()  # related_name="items" in OrderItem

    return render(request, 'order_detail.html', {
        'order': order,
        'order_items': order_items
    })


@login_required
def cancel_order(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)

    # ❌ only allow cancel if pending
    if order.status != "pending":
        messages.error(request, "You cannot cancel this order.")
        return redirect("order_history")

    order.status = "cancelled"
    order.save()

    # 🛒 GET ORDER ITEMS
    items = order.items.all()   # change if your related_name is different

    product_rows = ""
    for item in items:
        product_rows += f"""
        <tr>
            <td style="padding:10px;border:1px solid #ddd;">
                {item.product.name}
            </td>
            <td style="padding:10px;border:1px solid #ddd;text-align:center;">
                {item.quantity}
            </td>
            <td style="padding:10px;border:1px solid #ddd;text-align:right;">
                Rs {item.price}
            </td>
        </tr>
        """

    # 🎨 HTML EMAIL
    html_content = f"""
    <html>
    <body style="font-family:Arial;background:#f4f4f4;padding:20px;">

        <div style="max-width:650px;margin:auto;background:#fff;padding:20px;border-radius:10px;">

            <h2 style="color:#e74c3c;">❌ Order Cancelled</h2>

            <p><b>Order Number:</b> {order.order_number}</p>
            <p><b>User:</b> {order.user.username}</p>
            <p><b>Email:</b> {order.user.email}</p>
            <p><b>Address:</b> {order.address}</p>
            <p><b>Phone:</b> {order.phone}</p>

            <hr>

            <h3>🛒 Cancelled Products</h3>

            <table style="width:100%;border-collapse:collapse;">
                <tr style="background:#2c3e50;color:white;">
                    <th style="padding:10px;">Product</th>
                    <th style="padding:10px;">Qty</th>
                    <th style="padding:10px;">Price</th>
                </tr>

                {product_rows}
            </table>

            <hr>

            <p style="color:#777;font-size:12px;">
                This order has been cancelled by the {order.user.username}.
            </p>

        </div>

    </body>
    </html>
    """

    email = EmailMultiAlternatives(
        subject=f"❌ Order Cancelled - {order.order_number}",
        body="Order cancelled",
        from_email="yourgmail@gmail.com",
        to=["reshamchy2004@gmail.com"]
    )

    email.attach_alternative(html_content, "text/html")
    email.send()

    messages.success(request, "Order cancelled successfully.")
    return redirect("order_history")

def about(request):
    return render(request, 'abouts.html')

def contact(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        subject = request.POST.get("subject")
        message = request.POST.get("message")

        # 📧 EMAIL TO ADMIN
        admin_subject = f"New Contact Message: {subject}"

        admin_message = f"""
New Contact Form Submission:

Name: {name}
Email: {email}
Phone: {phone}
Subject: {subject}

Message:
{message}
        """
        send_mail(
            admin_subject,
            admin_message,
            settings.EMAIL_HOST_USER,
            ['reshamchy2004@gmail.com'],  # 🔥 change this
            fail_silently=False,
        )

        return redirect("contact")  # reload page after send
    return render(request, "contact.html")





def view_image(request, image_id):
    image = get_object_or_404(ProductImage, id=image_id)

    return render(request, 'view_image.html', {
        'image': image
    })


@login_required(login_url='login')
def custom_design_page(request):

    if request.method == "POST":

        user = request.user  # logged-in user

        name = request.POST.get("name")
        phone = request.POST.get("phone")
        ftype = request.POST.get("type")
        size = request.POST.get("size")
        budget = request.POST.get("budget")
        description = request.POST.get("description")
        image = request.FILES.get("image")

        # Save in DB
        CustomDesign.objects.create(
            user=user,
            name=name,
            phone=phone,
            furniture_type=ftype,
            size=size,
            budget=budget,
            description=description,
            image=image
        )

        # 📧 1. EMAIL TO ADMIN
        admin_subject = "New Custom Furniture Order"
        admin_message = f"""
New Custom Order Received:

User: {user.username}
Email: {user.email}

Name: {name}
Phone: {phone}
Type: {ftype}
Size: {size}
Budget: Rs {budget}

Description:
{description}
        """

        send_mail(
            admin_subject,
            admin_message,
            settings.EMAIL_HOST_USER,
            ["reshamchy2004@gmail.com"],
            fail_silently=False,
        )

        # 📧 2. SUCCESS EMAIL TO USER
        user_subject = "Your Custom Furniture Order Received"
        user_message = f"""
Hi {user.username},

We have successfully received your custom furniture request.

Our team will contact you soon within 24 hours.

Order Details:
- Type: {ftype}
- Size: {size}
- Budget: Rs {budget}

Thank you for choosing us!
        """

        send_mail(
            user_subject,
            user_message,
            settings.EMAIL_HOST_USER,
            [user.email],
            fail_silently=False,
        )

        return redirect("home")

    return render(request, "custom_design.html")

