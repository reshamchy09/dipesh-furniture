from decimal import Decimal

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
import random
import time
from datetime import timedelta

from django.urls import reverse
from app.models import FAQ, Product, Order, Delivery, ProductImage, ShopLocation, Testimonial
from django.utils import timezone
from app.models import HeroSlide, Category
from django.shortcuts import get_object_or_404
from django.core.mail import send_mail
from django.utils.html import strip_tags
from dashboard.models import ShopSetting
from django.utils.timezone import now
from decimal import Decimal, ROUND_HALF_UP
import io
import base64
import qrcode


# ─────────────────────────────────────────────
#  AUTH VIEWS
# ─────────────────────────────────────────────

def static_login(request):
    # If already logged in → go to admin dashboard
    if request.user.is_authenticated:
        return redirect("admin_home")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        # ❌ Invalid login
        if user is None:
            messages.error(request, "Invalid username or password.")
            return redirect("static_login")

        # ❌ Not staff → block login
        if not user.is_staff:
            messages.error(request, "Access denied! Admin only.")
            return redirect("static_login")

        # ✅ Staff user → proceed with OTP
        otp = str(random.randint(100000, 999999))
        request.session['otp'] = otp
        request.session['temp_user_id'] = user.id
        request.session['otp_time'] = int(time.time())

        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background:#f4f4f4; padding:20px;">
            <div style="max-width:500px;margin:auto;background:#fff;padding:20px;border-radius:10px;text-align:center;">
                <h2 style="color:#333;">🔐 Login Verification</h2>
                <p style="color:#555;font-size:15px;">Your OTP for login is:</p>
                <div style="
                    font-size:30px;font-weight:bold;color:#fff;
                    background:#007bff;padding:12px 20px;
                    display:inline-block;border-radius:8px;
                    letter-spacing:5px;margin:15px 0;">
                    {otp}
                </div>
                <p style="color:#777;font-size:13px;">⚠ This OTP will expire in <b>3 minutes</b>.</p>
                <p style="color:#999;font-size:12px;">If this wasn't you, ignore this email.</p>
            </div>
        </body>
        </html>
        """

        email = EmailMultiAlternatives(
            subject="Your Login OTP",
            body="",
            from_email=settings.EMAIL_HOST_USER,
             to=[user.email],   # ✅ FIX
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        return redirect("admin_verify_otp")
    return render(request, "dashboard/static_login.html")

def admin_verify_otp(request):
    if request.method == "POST":
        user_otp = request.POST.get("otp")
        session_otp = request.session.get('otp')
        otp_time = request.session.get('otp_time')
        user_id = request.session.get('temp_user_id')

        if not session_otp or not otp_time or not user_id:
            messages.error(request, "Session expired. Please login again.")
            return redirect("static_login")

        # Check 3-minute expiry
        if int(time.time()) - otp_time > 180:
            for key in ('otp', 'temp_user_id', 'otp_time'):
                request.session.pop(key, None)
            messages.error(request, "OTP expired. Please login again.")
            return redirect("static_login")

        if user_otp == session_otp:
            from django.contrib.auth.models import User
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                messages.error(request, "User not found. Please login again.")
                return redirect("static_login")

            login(request, user)

            for key in ('otp', 'temp_user_id', 'otp_time'):
                request.session.pop(key, None)

            return redirect("admin_home")

        else:
            messages.error(request, "Invalid OTP.")

    return render(request, "dashboard/verify_otp.html")


def resend_otp(request):
    if request.method == "POST":
        user_id = request.session.get('temp_user_id')
        if not user_id:
            messages.error(request, "Session expired. Please login again.")
            return redirect("static_login")

        from django.contrib.auth.models import User
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect("static_login")

        otp = str(random.randint(100000, 999999))
        request.session['otp'] = otp
        request.session['otp_time'] = int(time.time())

        html_content = f"""
        <html>
        <body style="font-family:Arial;text-align:center;">
            <h2>🔐 New OTP</h2>
            <h1 style="color:#007bff;">{otp}</h1>
            <p>This OTP is valid for 3 minutes.</p>
        </body>
        </html>
        """

        email = EmailMultiAlternatives(
            "Resend OTP", "",
            settings.EMAIL_HOST_USER,
            [user.email],
        )
        email.attach_alternative(html_content, "text/html")
        email.send()

        messages.success(request, "New OTP sent successfully.")

    return redirect("admin_verify_otp")


def logout(request):
    auth_logout(request)
    return redirect("static_login")


# ─────────────────────────────────────────────
#  DASHBOARD HOME
# ─────────────────────────────────────────────

@login_required(login_url='static_login')
def admin_home(request):
    today = timezone.now().date()
    yesterday = today - timedelta(days=1)

    context = {
        "username": request.user.get_full_name() or request.user.username,
        "product_count": Product.objects.count(),
        "today_sales": Order.objects.filter(created_at__date=today).count(),
        "yesterday_sales": Order.objects.filter(created_at__date=yesterday).count(),
        "delivery_count": Delivery.objects.filter(is_delivered=True).count(),
        "total_orders": Order.objects.count(),
        "pending_orders": Order.objects.filter(status='pending').count(),
    }

    return render(request, "dashboard/home.html", context)


# ─────────────────────────────────────────────
#  HERO SLIDE MANAGEMENT
# ─────────────────────────────────────────────

@login_required(login_url='static_login')
def hero_slide_list(request):
    slides = HeroSlide.objects.all()
    return render(request, "dashboard/hero_slides.html", {"slides": slides})


@login_required(login_url='static_login')
def add_hero_slide(request):
    if request.method == "POST":
        HeroSlide.objects.create(
            title=request.POST.get("title"),
            subtitle=request.POST.get("subtitle"),
            link_url=request.POST.get("link_url"),
            order=request.POST.get("order") or 0,
            image=request.FILES.get("image"),
        )
        return redirect("hero_slide_list")
    return render(request, "dashboard/add_hero_slide.html")


@login_required(login_url='static_login')
def edit_hero_slide(request, pk):
    slide = get_object_or_404(HeroSlide, pk=pk)
    if request.method == "POST":
        slide.title = request.POST.get("title")
        slide.subtitle = request.POST.get("subtitle")
        slide.link_url = request.POST.get("link_url")
        slide.order = request.POST.get("order") or 0
        if request.FILES.get("image"):
            slide.image = request.FILES.get("image")
        slide.save()
        return redirect("hero_slide_list")
    return render(request, "dashboard/edit_hero_slide.html", {"slide": slide})


@login_required(login_url='static_login')
def toggle_hero_slide(request, pk):
    slide = get_object_or_404(HeroSlide, pk=pk)
    slide.is_active = not slide.is_active
    slide.save()
    return redirect("hero_slide_list")


@login_required(login_url='static_login')
def delete_hero_slide(request, pk):
    get_object_or_404(HeroSlide, pk=pk).delete()
    return redirect("hero_slide_list")


# ─────────────────────────────────────────────
#  CATEGORY MANAGEMENT
# ─────────────────────────────────────────────

@login_required(login_url='static_login')
def category_list(request):
    return render(request, "dashboard/category_list.html", {
        "categories": Category.objects.all()
    })


@login_required(login_url='static_login')
def add_category(request):
    if request.method == "POST":
        Category.objects.create(
            name=request.POST.get("name"),
            slug=request.POST.get("slug"),
            description=request.POST.get("description"),
            image=request.FILES.get("image"),
        )
        return redirect("category_list")
    return render(request, "dashboard/add_category.html")


@login_required(login_url='static_login')
def edit_category(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        category.name = request.POST.get("name")
        category.slug = request.POST.get("slug")
        category.description = request.POST.get("description")
        if request.FILES.get("image"):
            category.image = request.FILES.get("image")
        category.save()
        return redirect("category_list")
    return render(request, "dashboard/edit_category.html", {"category": category})


@login_required(login_url='static_login')
def delete_category(request, pk):
    get_object_or_404(Category, pk=pk).delete()
    return redirect("category_list")


# ─────────────────────────────────────────────
#  PRODUCT MANAGEMENT
# ─────────────────────────────────────────────

@login_required(login_url='static_login')
def admin_product_list(request):
    products = Product.objects.select_related('category').all()
    return render(request, "dashboard/product_list.html", {"products": products})


@login_required(login_url='static_login')
def add_product(request):
    categories = Category.objects.all()
    if request.method == "POST":
        Product.objects.create(
            name=request.POST.get("name"),
            slug=request.POST.get("slug"),
            category_id=request.POST.get("category"),
            description=request.POST.get("description"),
            price=request.POST.get("price"),
            discount_price=request.POST.get("discount_price") or None,
            stock=request.POST.get("stock"),
            is_available=bool(request.POST.get("is_available")),
            delivery_type=request.POST.get("delivery_type"),
            delivery_fee=request.POST.get("delivery_fee") or 0,
            featured=bool(request.POST.get("featured")),
        )
        return redirect("product_list")
    return render(request, "dashboard/add_product.html", {"categories": categories})


@login_required(login_url='static_login')
def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    categories = Category.objects.all()
    if request.method == "POST":
        product.name = request.POST.get("name")
        product.slug = request.POST.get("slug")
        product.category_id = request.POST.get("category")
        product.description = request.POST.get("description")
        product.price = request.POST.get("price")
        product.discount_price = request.POST.get("discount_price") or None
        product.stock = request.POST.get("stock")
        product.delivery_type = request.POST.get("delivery_type")
        product.delivery_fee = request.POST.get("delivery_fee") or 0
        product.featured = bool(request.POST.get("featured"))
        product.save()
        return redirect("product_list")
    return render(request, "dashboard/edit_product.html", {
        "product": product,
        "categories": categories,
    })


@login_required(login_url='static_login')
def delete_product(request, pk):
    get_object_or_404(Product, pk=pk).delete()
    return redirect("product_list")


@login_required(login_url='static_login')
def add_product_image(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == "POST":
        ProductImage.objects.create(
            product=product,
            image=request.FILES.get("image"),
            alt_text=request.POST.get("alt_text"),
            is_primary=bool(request.POST.get("is_primary")),
        )
        return redirect("product_list")
    return render(request, "dashboard/add_product_image.html", {"product": product})


# ─────────────────────────────────────────────
#  ORDER MANAGEMENT
# ─────────────────────────────────────────────

@login_required(login_url='static_login')
def order_list(request):
    orders = Order.objects.select_related('user').all()
    return render(request, "dashboard/order_list.html", {"orders": orders})


@login_required(login_url='static_login')
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
 
    # ── LOCATION ─────────────────────────────────────────────
    has_location = (
        order.latitude is not None and
        order.longitude is not None
    )
 
    # ── DELIVERY CHARGE ───────────────────────────────────────
    delivery_charge = Decimal(
        order.delivery_location.delivery_charge
        if order.delivery_location else 0
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
 
    # ── SUBTOTAL (sum of items, before any discount/tax) ──────
    subtotal = sum(
        Decimal(item.quantity) * Decimal(item.price)
        for item in order.items.all()
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
 
    # ── DISCOUNT (stored on order; default 0 if field absent) ─
    # Assumes order.discount_amount is a Decimal/numeric field.
    # If you store a percentage instead, convert here:
    #   discount = subtotal * Decimal(order.discount_percent) / 100
    discount = Decimal(
        getattr(order, "discount_amount", 0) or 0
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
 
    # ── TAXABLE AMOUNT (subtotal after discount) ───────────────
    taxable_amount = (subtotal - discount).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
 
    # ── VAT 13% (on taxable amount) ───────────────────────────
    VAT_RATE = Decimal("0.13")
    vat_amount = (taxable_amount * VAT_RATE).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
 
    # ── GRAND TOTAL ───────────────────────────────────────────
    grand_total = (taxable_amount + vat_amount + delivery_charge).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
 
    context = {
        "order": order,
        "has_location": has_location,
 
        # breakdown
        "subtotal":        subtotal,
        "discount":        discount,
        "taxable_amount":  taxable_amount,
        "vat_amount":      vat_amount,
        "delivery_charge": delivery_charge,
        "grand_total":     grand_total,
    }
 
    return render(request, "dashboard/order_detail.html", context)
 



@login_required(login_url='static_login')
def update_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
 
    if request.method == "POST":
        new_status = request.POST.get("status")
 
        valid_transitions = {
            "pending":    ["processing", "cancelled"],
            "processing": ["shipped"],
            "shipped":    ["delivered"],
            "delivered":  [],
            "cancelled":  [],
        }
 
        allowed_statuses = valid_transitions.get(order.status, [])
 
        if new_status not in allowed_statuses:
            messages.error(request, "Invalid status transition.")
            return redirect("order_list")
 
        order.status = new_status
        order.save()
 
        # ✅ FIX: call the HELPER, not the view
        bill_html = ""
        if new_status == "processing":
            bill_html = generate_bill_html(order)
 
        subject = f"Order #{order.order_number} Status Updated"
        html_content = f"""
        <html>
        <body style="font-family:Arial; background:#f4f4f4; padding:20px;">
            <div style="max-width:700px; margin:auto; background:white;
                        border-radius:10px; overflow:hidden;">
                <div style="background:#111827; color:white; padding:30px; text-align:center;">
                    <h1>Order Status Updated</h1>
                </div>
                <div style="padding:30px;">
                    <h2>Hello {order.first_name} {order.last_name}</h2>
                    <p>Your order status is now: <strong>{new_status.title()}</strong></p>
                    <p><strong>Order Number:</strong> {order.order_number}</p>
                    {bill_html}
                    <div style="margin-top:30px;">
                        <p>Thank you for shopping with us.</p>
                        <p>Regards,<br>Your Store Team</p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
 
        try:
            text_content = strip_tags(html_content)
            email = EmailMultiAlternatives(
                subject,
                text_content,
                settings.EMAIL_HOST_USER,
                [order.email]
            )
            email.attach_alternative(html_content, "text/html")
            email.send()
            messages.success(request, "Order updated successfully.")
        except Exception as e:
            messages.error(request, f"Email failed: {str(e)}")
 
    return redirect("order_list")
 
 
@login_required(login_url='static_login')
def cancel_order(request, pk):
    order = get_object_or_404(Order, pk=pk)
    order.status = "cancelled"
    order.save()
    return redirect("order_list")


def generate_bill_html(order):
    from decimal import Decimal, ROUND_HALF_UP
    from django.utils.timezone import now
 
    shop = ShopSetting.objects.first()
    order_items = order.items.all()
 
    subtotal = Decimal("0.00")
    items_html = ""
 
    for item in order_items:
        total_price = Decimal(item.quantity) * Decimal(item.price)
        subtotal += total_price
        items_html += f"""
        <tr>
            <td style="padding:10px 8px;">{item.product.name}</td>
            <td align="center">{item.quantity}</td>
            <td align="right">Rs.&nbsp;{item.price}</td>
            <td align="right">Rs.&nbsp;{total_price:.2f}</td>
        </tr>
        """
 
    VAT_RATE = Decimal("0.13")
    discount = Decimal(getattr(order, "discount_amount", 0) or 0)
    delivery_charge = Decimal(
        order.delivery_location.delivery_charge
        if order.delivery_location else 0
    )
 
    taxable_amount = subtotal - discount
    vat_amount     = (taxable_amount * VAT_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    grand_total    = taxable_amount + vat_amount + delivery_charge
 
    issue_date = now().strftime("%Y-%m-%d %H:%M")
    sale_date  = getattr(order, "created_at", now()).strftime("%Y-%m-%d %H:%M")
 
    shop_qr_html = (
        f"<img src='{shop.shop_qr_code.url}' style='width:70px;border-radius:4px;background:#fff;padding:4px;'/>"
        if shop and shop.shop_qr_code else ""
    )
    bank_qr_html = (
        f"<img src='{shop.bank_qr_code.url}' style='width:100px;border-radius:4px;'/>"
        if shop and shop.bank_qr_code else ""
    )
 
    def s(attr): return getattr(shop, attr, "") or "" if shop else ""
 
    return f"""
    <div style="font-family:'Segoe UI',Arial,sans-serif;max-width:720px;border:1px solid #ddd;
                border-radius:10px;overflow:hidden;background:#fff;">
 
        <!-- HEADER -->
        <div style="background:#1a1a2e;color:#fff;padding:24px 30px;
                    display:flex;justify-content:space-between;align-items:flex-start;">
            <div>
                <div style="font-size:26px;font-weight:700;letter-spacing:-0.5px;">INVOICE</div>
                <div style="font-size:12px;color:rgba(255,255,255,0.55);margin-top:4px;">
                    No. <strong style="color:#f5c842;">INV-{order.order_number}</strong>
                    &nbsp;·&nbsp; Order <strong style="color:#f5c842;">#{order.order_number}</strong>
                </div>
            </div>
            {shop_qr_html}
        </div>
 
        <!-- DATES STRIP -->
        <div style="display:flex;background:#f7f5f0;border-bottom:1px solid #ece9e2;font-size:12px;">
            <div style="flex:1;padding:12px 24px;border-right:1px solid #ece9e2;">
                <div style="color:#9e9a91;font-weight:600;text-transform:uppercase;letter-spacing:.8px;font-size:10px;">Sale Date</div>
                <div style="font-weight:600;color:#1a1a2e;margin-top:2px;">{sale_date}</div>
            </div>
            <div style="flex:1;padding:12px 24px;border-right:1px solid #ece9e2;">
                <div style="color:#9e9a91;font-weight:600;text-transform:uppercase;letter-spacing:.8px;font-size:10px;">Issue Date</div>
                <div style="font-weight:600;color:#1a1a2e;margin-top:2px;">{issue_date}</div>
            </div>
            <div style="flex:1;padding:12px 24px;">
                <div style="color:#9e9a91;font-weight:600;text-transform:uppercase;letter-spacing:.8px;font-size:10px;">Status</div>
                <div style="margin-top:4px;">
                    <span style="background:#e8f5e9;color:#2e7d32;font-size:10px;font-weight:700;
                                 letter-spacing:.8px;padding:2px 8px;border-radius:20px;">
                        {order.status.title()}
                    </span>
                </div>
            </div>
        </div>
 
        <!-- SHOP | CUSTOMER -->
        <div style="display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid #ece9e2;">
            <div style="padding:22px 30px;border-right:1px solid #ece9e2;">
                <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;
                            color:#f5c842;margin-bottom:12px;">Shop Details</div>
                <div style="font-size:14px;font-weight:700;color:#1a1a2e;margin-bottom:6px;">{s('shop_name')}</div>
                <div style="font-size:12px;color:#6b6760;line-height:1.7;">
                    {s('physical_address')}<br>
                    {s('email')}<br>
                    {s('contact_number')}<br>
                    PAN: {s('pan_number')}
                </div>
            </div>
            <div style="padding:22px 30px;">
                <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;
                            color:#f5c842;margin-bottom:12px;">Customer Details</div>
                <div style="font-size:14px;font-weight:700;color:#1a1a2e;margin-bottom:6px;">
                    {order.first_name} {order.last_name}
                </div>
                <div style="font-size:12px;color:#6b6760;line-height:1.7;">
                    {order.email}
                </div>
            </div>
        </div>
 
        <!-- ITEMS TABLE -->
        <div style="padding:24px 30px 0;">
            <table width="100%" cellpadding="0" cellspacing="0"
                   style="border-collapse:collapse;font-size:13px;">
                <thead>
                    <tr style="border-bottom:2px solid #1a1a2e;">
                        <th align="left"  style="padding:0 0 10px;color:#6b6760;font-size:10px;letter-spacing:1.2px;text-transform:uppercase;">Product</th>
                        <th align="center" style="padding:0 0 10px;color:#6b6760;font-size:10px;letter-spacing:1.2px;text-transform:uppercase;">Qty</th>
                        <th align="right"  style="padding:0 0 10px;color:#6b6760;font-size:10px;letter-spacing:1.2px;text-transform:uppercase;">Price</th>
                        <th align="right"  style="padding:0 0 10px;color:#6b6760;font-size:10px;letter-spacing:1.2px;text-transform:uppercase;">Total</th>
                    </tr>
                </thead>
                <tbody>
                    {items_html}
                </tbody>
            </table>
        </div>
 
        <!-- TOTALS BREAKDOWN -->
        <div style="padding:16px 30px 24px;">
            <table width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;">
                <tr>
                    <td style="padding:5px 0;color:#6b6760;">Subtotal</td>
                    <td align="right" style="padding:5px 0;color:#1a1a2e;font-weight:500;">Rs.&nbsp;{subtotal:.2f}</td>
                </tr>
                <tr>
                    <td style="padding:5px 0;color:#c0392b;">Discount</td>
                    <td align="right" style="padding:5px 0;color:#c0392b;font-weight:500;">- Rs.&nbsp;{discount:.2f}</td>
                </tr>
                <tr style="border-top:1px dashed #ddd;">
                    <td style="padding:7px 0;color:#6b6760;font-weight:600;">Taxable Amount</td>
                    <td align="right" style="padding:7px 0;color:#1a1a2e;font-weight:600;">Rs.&nbsp;{taxable_amount:.2f}</td>
                </tr>
                <tr>
                    <td style="padding:5px 0;color:#6b6760;">VAT (13%)</td>
                    <td align="right" style="padding:5px 0;color:#1a1a2e;font-weight:500;">Rs.&nbsp;{vat_amount:.2f}</td>
                </tr>
                <tr>
                    <td style="padding:5px 0;color:#6b6760;">Delivery Charge</td>
                    <td align="right" style="padding:5px 0;color:#1a1a2e;font-weight:500;">Rs.&nbsp;{delivery_charge:.2f}</td>
                </tr>
                <tr style="border-top:2px solid #1a1a2e;">
                    <td style="padding:12px 0 4px;font-size:15px;font-weight:700;color:#1a1a2e;">
                        Grand Total
                        <span style="font-size:10px;font-weight:500;color:#9e9a91;">(VAT inclusive)</span>
                    </td>
                    <td align="right" style="padding:12px 0 4px;font-size:20px;font-weight:700;color:#1a1a2e;">
                        Rs.&nbsp;{grand_total:.2f}
                    </td>
                </tr>
                <tr>
                    <td colspan="2" align="right" style="font-size:11px;color:#9e9a91;">
                        Tax amount included: Rs.&nbsp;{vat_amount:.2f}
                    </td>
                </tr>
            </table>
        </div>
 
        <!-- PAYMENT -->
        <div style="display:grid;grid-template-columns:1fr 1fr;background:#f7f5f0;
                    border-top:1px solid #ece9e2;">
            <div style="padding:20px 30px;border-right:1px solid #ece9e2;">
                <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;
                            color:#f5c842;margin-bottom:12px;">Payment Info</div>
                <div style="font-size:12px;color:#6b6760;line-height:1.9;">
                    <b style="color:#1a1a2e;">Mode:</b> Cash / Online / Bank Transfer<br>
                    <b style="color:#1a1a2e;">Bank:</b> {s('bank_name')}<br>
                    <b style="color:#1a1a2e;">Account No:</b> {s('bank_account_number')}<br>
                    <b style="color:#1a1a2e;">PAN No:</b> {s('pan_number')}
                </div>
            </div>
            <div style="padding:20px 30px;display:flex;flex-direction:column;
                        align-items:center;justify-content:center;">
                <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;
                            color:#f5c842;margin-bottom:10px;">Bank QR</div>
                {bank_qr_html}
            </div>
        </div>
 
        <!-- FOOTER -->
        <div style="background:#1a1a2e;color:rgba(255,255,255,0.5);text-align:center;
                    padding:14px;font-size:12px;">
            Thank you for shopping with
            <strong style="color:#f5c842;">{s('shop_name') or 'our store'}</strong> ❤️
        </div>
 
    </div>
    """
 
 
 

def _build_bill_context(request, order, include_qr=False):
    """Shared context builder for both admin and public bill views."""
    shop = ShopSetting.objects.first()

    delivery_charge = Decimal(
        order.delivery_location.delivery_charge
        if order.delivery_location else 0
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    order_items = []
    subtotal = Decimal("0.00")
    for item in order.items.all():
        line_total = (Decimal(str(item.quantity)) * Decimal(str(item.price))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        subtotal += line_total
        order_items.append({"item": item, "line_total": line_total})

    subtotal = subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    discount = Decimal(
        getattr(order, "discount_amount", 0) or 0
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    taxable_amount = (subtotal - discount).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    vat_amount = (taxable_amount * Decimal("0.13")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    grand_total = (taxable_amount + vat_amount + delivery_charge).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    # QR code (only for admin view)
    bill_qr = None
    if include_qr:
        bill_url = request.build_absolute_uri(
            reverse('order_bill_public', args=[order.pk])
        )
        qr = qrcode.QRCode(version=1, box_size=6, border=2)
        qr.add_data(bill_url)
        qr.make(fit=True)
        buffer = io.BytesIO()
        qr.make_image(fill_color="black", back_color="white").save(buffer, format="PNG")
        bill_qr = f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"

    return {
        "order":           order,
        "shop":            shop or {},
        "order_items":     order_items,
        "subtotal":        subtotal,
        "discount":        discount,
        "taxable_amount":  taxable_amount,
        "vat_amount":      vat_amount,
        "delivery_charge": delivery_charge,
        "grand_total":     grand_total,
        "bill_qr":         bill_qr,
    }


@login_required(login_url='static_login')
def order_bill(request, pk):
    order = get_object_or_404(Order, pk=pk)
    context = _build_bill_context(request, order, include_qr=True)
    return render(request, "dashboard/order_bill.html", context)


def order_bill_public(request, pk):
    order = get_object_or_404(Order, pk=pk)
    context = _build_bill_context(request, order, include_qr=False)
    return render(request, "dashboard/public_order_bill.html", context)


@login_required(login_url='static_login')
def sales_page(request):
    today = timezone.now().date()
    yesterday = today - timedelta(days=1)
    context = {
        "today_sales": Order.objects.filter(created_at__date=today).count(),
        "yesterday_sales": Order.objects.filter(created_at__date=yesterday).count(),
        "total_orders": Order.objects.count(),
        "pending_orders": Order.objects.filter(status='pending').count(),
        "delivered_orders": Order.objects.filter(status='delivered').count(),
    }
    return render(request, "dashboard/sales.html", context)


# ─────────────────────────────────────────────
#  SHOP LOCATION MANAGEMENT
# ─────────────────────────────────────────────

@login_required(login_url='static_login')
def shop_location_list(request):
    return render(request, "dashboard/shop_location_list.html", {
        "locations": ShopLocation.objects.all()
    })


@login_required(login_url='static_login')
def add_shop_location(request):
    if request.method == "POST":
        ShopLocation.objects.create(
            name=request.POST.get("name"),
            address=request.POST.get("address"),
            phone=request.POST.get("phone"),
            email=request.POST.get("email"),
            iframe_url=request.POST.get("iframe_url"),
            working_hours=request.POST.get("working_hours"),
            is_active=bool(request.POST.get("is_active")),
        )
        return redirect("shop_location_list")
    return render(request, "dashboard/add_shop_location.html")


@login_required(login_url='static_login')
def edit_shop_location(request, pk):
    location = get_object_or_404(ShopLocation, pk=pk)
    if request.method == "POST":
        location.name = request.POST.get("name")
        location.address = request.POST.get("address")
        location.phone = request.POST.get("phone")
        location.email = request.POST.get("email")
        location.iframe_url = request.POST.get("iframe_url")
        location.working_hours = request.POST.get("working_hours")
        location.is_active = bool(request.POST.get("is_active"))
        location.save()
        return redirect("shop_location_list")
    return render(request, "dashboard/edit_shop_location.html", {"location": location})


@login_required(login_url='static_login')
def delete_shop_location(request, pk):
    get_object_or_404(ShopLocation, pk=pk).delete()
    return redirect("shop_location_list")


@login_required(login_url='static_login')
def toggle_shop_location(request, pk):
    location = get_object_or_404(ShopLocation, pk=pk)
    location.is_active = not location.is_active
    location.save()
    return redirect("shop_location_list")


# ─────────────────────────────────────────────
#  TESTIMONIAL MANAGEMENT
# ─────────────────────────────────────────────

@login_required(login_url='static_login')
def testimonial_list(request):
    return render(request, "dashboard/testimonial_list.html", {
        "testimonials": Testimonial.objects.all()
    })


@login_required(login_url='static_login')
def add_testimonial(request):
    if request.method == "POST":
        Testimonial.objects.create(
            name=request.POST.get("name"),
            position=request.POST.get("position"),
            content=request.POST.get("content"),
            rating=request.POST.get("rating"),
            is_active=bool(request.POST.get("is_active")),
            image=request.FILES.get("image"),
        )
        return redirect("testimonial_list")
    return render(request, "dashboard/add_testimonial.html")


@login_required(login_url='static_login')
def edit_testimonial(request, pk):
    testimonial = get_object_or_404(Testimonial, pk=pk)
    if request.method == "POST":
        testimonial.name = request.POST.get("name")
        testimonial.position = request.POST.get("position")
        testimonial.content = request.POST.get("content")
        testimonial.rating = request.POST.get("rating")
        testimonial.is_active = bool(request.POST.get("is_active"))
        if request.FILES.get("image"):
            testimonial.image = request.FILES.get("image")
        testimonial.save()
        return redirect("testimonial_list")
    return render(request, "dashboard/edit_testimonial.html", {"testimonial": testimonial})


@login_required(login_url='static_login')
def delete_testimonial(request, pk):
    get_object_or_404(Testimonial, pk=pk).delete()
    return redirect("testimonial_list")


@login_required(login_url='static_login')
def toggle_testimonial(request, pk):
    testimonial = get_object_or_404(Testimonial, pk=pk)
    testimonial.is_active = not testimonial.is_active
    testimonial.save()
    return redirect("testimonial_list")


# ─────────────────────────────────────────────
#  FAQ MANAGEMENT
# ─────────────────────────────────────────────

@login_required(login_url='static_login')
def faq_list(request):
    return render(request, "dashboard/faq_list.html", {
        "faqs": FAQ.objects.all()
    })


@login_required(login_url='static_login')
def add_faq(request):
    if request.method == "POST":
        FAQ.objects.create(
            question=request.POST.get("question"),
            answer=request.POST.get("answer"),
            order=request.POST.get("order") or 0,
            is_active=bool(request.POST.get("is_active")),
        )
        return redirect("faq_list")
    return render(request, "dashboard/add_faq.html")


@login_required(login_url='static_login')
def edit_faq(request, pk):
    faq = get_object_or_404(FAQ, pk=pk)
    if request.method == "POST":
        faq.question = request.POST.get("question")
        faq.answer = request.POST.get("answer")
        faq.order = request.POST.get("order") or 0
        faq.is_active = bool(request.POST.get("is_active"))
        faq.save()
        return redirect("faq_list")
    return render(request, "dashboard/edit_faq.html", {"faq": faq})


@login_required(login_url='static_login')
def delete_faq(request, pk):
    get_object_or_404(FAQ, pk=pk).delete()
    return redirect("faq_list")


@login_required(login_url='static_login')
def toggle_faq(request, pk):
    faq = get_object_or_404(FAQ, pk=pk)
    faq.is_active = not faq.is_active
    faq.save()
    return redirect("faq_list")


@login_required(login_url='static_login')
def move_faq_up(request, pk):
    faq = get_object_or_404(FAQ, pk=pk)
    prev_faq = FAQ.objects.filter(order__lt=faq.order).order_by('-order').first()
    if prev_faq:
        faq.order, prev_faq.order = prev_faq.order, faq.order
        faq.save()
        prev_faq.save()
    return redirect("faq_list")


@login_required(login_url='static_login')
def move_faq_down(request, pk):
    faq = get_object_or_404(FAQ, pk=pk)
    next_faq = FAQ.objects.filter(order__gt=faq.order).order_by('order').first()
    if next_faq:
        faq.order, next_faq.order = next_faq.order, faq.order
        faq.save()
        next_faq.save()
    return redirect("faq_list")


@login_required(login_url='static_login')
def ShopSettings(request):

    shop, created = ShopSetting.objects.get_or_create(
        id=1,
        defaults={'shop_name': 'My Furniture Shop'}
    )

    if request.method == 'POST':

        # ================= BASIC INFO =================
        shop.shop_name = request.POST.get('shop_name')
        shop.tagline = request.POST.get('tagline')
        shop.about_us = request.POST.get('about_us')

        # ================= CONTACT =================
        shop.contact_number = request.POST.get('contact_number')
        shop.whatsapp_number = request.POST.get('whatsapp_number')
        shop.email = request.POST.get('email')
        shop.physical_address = request.POST.get('physical_address')

        # ================= OWNER =================
        shop.owner_name = request.POST.get('owner_name')
        shop.owner_message = request.POST.get('owner_message')

        # ================= SOCIAL =================
        shop.facebook = request.POST.get('facebook')
        shop.instagram = request.POST.get('instagram')
        shop.youtube = request.POST.get('youtube')
        shop.tiktok = request.POST.get('tiktok')

        # ================= GOOGLE MAP =================
        shop.google_map_iframe = request.POST.get('google_map_iframe', '').strip()

        # ================= BILLING INFO (NEW FIX) =================
        shop.pan_number = request.POST.get('pan_number')
        shop.bank_name = request.POST.get('bank_name')
        shop.bank_account_number = request.POST.get('bank_account_number')

        # ================= FILES =================
        if request.FILES.get('logo'):
            shop.logo = request.FILES['logo']

        if request.FILES.get('owner_photo'):
            shop.owner_photo = request.FILES['owner_photo']

        if request.FILES.get('shop_qr_code'):
            shop.shop_qr_code = request.FILES['shop_qr_code']

        if request.FILES.get('bank_qr_code'):
            shop.bank_qr_code = request.FILES['bank_qr_code']

        shop.save()

        return redirect('shop_setting')

    return render(request, 'setting.html', {
        'shop': shop
    })