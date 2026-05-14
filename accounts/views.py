from datetime import datetime, timedelta

from django.shortcuts import render, redirect
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Profile
from app.models import FAQ, Category, HeroSlide, Product, Testimonial
from .forms import CustomUserCreationForm
from .utils import generate_otp
from django.core.mail import send_mail
from django.utils import timezone
from django.core.mail import EmailMultiAlternatives
from django.contrib.auth.models import User


def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data['email']
            otp = generate_otp()

            # store session data
            request.session['registration_data'] = {
                'username': form.cleaned_data['username'],
                'email': email,
                'password1': form.cleaned_data['password1'],
                'password2': form.cleaned_data['password2'],
                'otp': otp,
                'otp_time': str(timezone.now())
            }

            # 🎨 HTML EMAIL CONTENT
            html_content = f"""
            <html>
            <body style="margin:0;padding:0;background:#f4f4f4;font-family:Arial;">

            <div style="max-width:600px;margin:20px auto;background:#fff;border-radius:10px;overflow:hidden;">

                <div style="background:#2c3e50;color:#fff;padding:20px;text-align:center;">
                    <h2 style="margin:0;">Furniture Store 🔐 OTP</h2>
                </div>

                <div style="padding:30px;text-align:center;">

                    <h3>Verification Code</h3>

                    <p>Your OTP code is:</p>

                    <div style="font-size:28px;font-weight:bold;
                                letter-spacing:6px;
                                background:#f1f1f1;
                                padding:15px;
                                display:inline-block;
                                border-radius:8px;">
                        {otp}
                    </div>

                    <p style="margin-top:20px;color:#777;">
                        This OTP will expire in <b>5 minutes</b>.
                    </p>

                    <p style="font-size:12px;color:#999;">
                        If you did not request this, ignore this email.
                    </p>

                </div>

                <div style="background:#f1f1f1;text-align:center;padding:10px;font-size:12px;">
                    Furniture Store © 2026
                </div>

            </div>

            </body>
            </html>
            """

            # send email
            email_message = EmailMultiAlternatives(
                subject="Your OTP Verification Code 🔐",
                body=f"Your OTP is: {otp}",
                from_email="yourgmail@gmail.com",
                to=[email]
            )

            email_message.attach_alternative(html_content, "text/html")
            email_message.send()

            return redirect('verify_otp')

    else:
        form = CustomUserCreationForm()

    return render(request, 'register.html', {'form': form})


def verify_otp(request):
    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        data = request.session.get('registration_data')

        # 🔴 No session data
        if not data:
            return redirect('register')

        # ⏳ OTP expiry check (5 minutes)
        otp_time = datetime.fromisoformat(data['otp_time'])

        if timezone.now() > otp_time + timedelta(minutes=5):
            del request.session['registration_data']
            return render(request, 'verify_otp.html', {
                'error': 'OTP expired. Please register again.'
            })

        # ❌ Wrong OTP
        if entered_otp != data['otp']:
            return render(request, 'verify_otp.html', {
                'error': 'Invalid OTP. Please try again.'
            })

        # ✅ Create user
        user = User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=data['password1']
        )

        login(request, user)

        # 🎉 SEND WELCOME EMAIL (HTML)
        html_content = f"""
        <html>
        <body style="font-family:Arial;background:#f4f4f4;padding:20px;">
            <div style="max-width:600px;margin:auto;background:white;padding:20px;border-radius:10px;">
                
                <h2 style="color:#2c3e50;">Welcome to Furniture Store 🪑✨</h2>

                <p>Hi <b>{user.username}</b>,</p>

                <p>Your account has been successfully created 🎉</p>

                <p>Start shopping your dream furniture:</p>

                <ul>
                    <li>🛋️ Sofas</li>
                    <li>🪑 Chairs</li>
                    <li>🛏️ Beds</li>
                    <li>🗄️ Storage Units</li>
                </ul>

                <div style="text-align:center;margin:25px;">
                    <a href="https://yourwebsite.com"
                       style="background:#27ae60;color:white;padding:12px 20px;
                              text-decoration:none;border-radius:5px;">
                        🛍️ Start Shopping
                    </a>
                </div>

                <p>We’re happy to have you ❤️</p>

                <p><b>Furniture Store Team</b></p>

            </div>
        </body>
        </html>
        """

        email = EmailMultiAlternatives(
            subject="Welcome to Furniture Store 🪑✨",
            body="Welcome to Furniture Store!",
            from_email="yourgmail@gmail.com",
            to=[user.email]
        )

        email.attach_alternative(html_content, "text/html")
        email.send()

        # 🧹 Clean session
        del request.session['registration_data']

        return redirect('home')

    return render(request, 'verify_otp.html')









def home(request):
    hero_slides = HeroSlide.objects.filter(is_active=True)
    featured_products = Product.objects.filter(featured=True, is_available=True)[:8]
    categories = Category.objects.all()[:6]
    testimonials = Testimonial.objects.filter(is_active=True)[:6]
    faqs = FAQ.objects.filter(is_active=True)[:5]
    
    context = {
        'hero_slides': hero_slides,
        'featured_products': featured_products,
        'categories': categories,
        'testimonials': testimonials,
        'faqs': faqs,
    }
    return render(request, 'home.html', context)


@login_required
def profile(request):
    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        # ===== UPDATE PROFILE =====
        if form_type == 'update_profile':
            request.user.username = request.POST.get('username')
            request.user.save()

            profile.phone = request.POST.get('phone')
            profile.address = request.POST.get('address')
            profile.city = request.POST.get('city')
            profile.postal_code = request.POST.get('postal_code')
            profile.save()

            messages.success(request, "Profile updated successfully!")
            return redirect('profile')

        # ===== CHANGE PASSWORD =====
        elif form_type == 'change_password':
            form = PasswordChangeForm(request.user, request.POST)

            if form.is_valid():
                user = form.save()
                update_session_auth_hash(request, user)  # keep logged in
                messages.success(request, "Password changed successfully!")
            else:
                messages.error(request, "Password change failed. Check inputs.")

            return redirect('profile')

    return render(request, 'profile.html', {'profile': profile})