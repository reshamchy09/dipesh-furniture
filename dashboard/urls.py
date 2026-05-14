from django.urls import path

from dashboard.models import ShopSetting
from .views import static_login, admin_home
from . import views

urlpatterns = [
    path('admin_login/', static_login, name='static_login'),
    path('shop-setting/', views.ShopSettings, name='shop_setting'),
    path('dashboard/', admin_home, name='admin_home'),
    path('admin_verify-otp/', views.admin_verify_otp, name='admin_verify_otp'),
    path('resend-otp/', views.resend_otp, name='resend_otp'), 


    path('hero-slides/', views.hero_slide_list, name='hero_slide_list'),
    path('hero-slides/add/', views.add_hero_slide, name='add_hero_slide'),
    path('hero-slides/edit/<int:pk>/', views.edit_hero_slide, name='edit_hero_slide'),
    path('hero-slides/delete/<int:pk>/', views.delete_hero_slide, name='delete_hero_slide'),
    path('hero-slides/toggle/<int:pk>/', views.toggle_hero_slide, name='toggle_hero_slide'), 


      # 📂 Categories
    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.add_category, name='add_category'),
    path('categories/edit/<int:pk>/', views.edit_category, name='edit_category'),
    path('categories/delete/<int:pk>/', views.delete_category, name='delete_category'),

    # 🛒 Products
    path('admin_product_list/', views.admin_product_list, name='admin_product_list'),
    path('products/add/', views.add_product, name='add_product'),
    path('products/edit/<int:pk>/', views.edit_product, name='edit_product'),
    path('products/delete/<int:pk>/', views.delete_product, name='delete_product'),


      # 📦 Orders
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/update-status/<int:pk>/', views.update_order_status, name='update_order_status'),
    path('orders/cancel/<int:pk>/', views.cancel_order, name='cancel_order'),
    path('orders/<int:pk>/bill/', views.order_bill, name='order_bill'),
    path('bill/<int:pk>/public/',  views.order_bill_public, name='order_bill_public'),

    # 💰 Sales
    path('sales/', views.sales_page, name='sales_page'),


    # locations
    path('locations/', views.shop_location_list, name='shop_location_list'),
    path('locations/add/', views.add_shop_location, name='add_shop_location'),
    path('locations/edit/<int:pk>/', views.edit_shop_location, name='edit_shop_location'),
    path('locations/delete/<int:pk>/', views.delete_shop_location, name='delete_shop_location'),
    path('locations/toggle/<int:pk>/', views.toggle_shop_location, name='toggle_shop_location'),


    # Testimonials
    path('testimonials/', views.testimonial_list, name='testimonial_list'),
path('testimonials/add/', views.add_testimonial, name='add_testimonial'),
path('testimonials/edit/<int:pk>/', views.edit_testimonial, name='edit_testimonial'),
path('testimonials/delete/<int:pk>/', views.delete_testimonial, name='delete_testimonial'),
path('testimonials/toggle/<int:pk>/', views.toggle_testimonial, name='toggle_testimonial'),







# FAQ
path('faqs/', views.faq_list, name='faq_list'),
path('faqs/add/', views.add_faq, name='add_faq'),
path('faqs/edit/<int:pk>/', views.edit_faq, name='edit_faq'),
path('faqs/delete/<int:pk>/', views.delete_faq, name='delete_faq'),
path('faqs/toggle/<int:pk>/', views.toggle_faq, name='toggle_faq'),

# optional ordering
path('faqs/up/<int:pk>/', views.move_faq_up, name='move_faq_up'),
path('faqs/down/<int:pk>/', views.move_faq_down, name='move_faq_down'),
]