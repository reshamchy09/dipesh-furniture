from django.urls import path, include
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),

    # Custom logout URL with redirect to home
    path('logout/', LogoutView.as_view(next_page='home', http_method_names=['get', 'post']), name='logout'),

    # Home page
    path('', views.home, name='home'),
    path('profile/', views.profile, name='profile'),
      path('verify-otp/', views.verify_otp, name='verify_otp'),

    # Include auth URLs BUT exclude logout to prevent conflicts
    path('', include('django.contrib.auth.urls')),
]
