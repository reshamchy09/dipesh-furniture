from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('add-to-cart/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.cart_view, name='cart_view'),
    path('update-cart/', views.update_cart, name='update_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order-success/<str:order_number>/', views.order_success, name='order_success'),
     path('order/<str:order_number>/', views.order_detail, name='order_detail'),
    path('locations/', views.shop_locations, name='shop_locations'),
    path('orders/', views.order_history, name='order_history'),
    path('order/cancel/<str:order_number>/',views.cancel_order,name='cancel_order' ),


    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('image/<int:image_id>/', views.view_image, name='view_image'),
    path('custom-design/', views.custom_design_page, name='custom_design_page'),
    path('faq/', views.faq_page, name='faq'),
    path('testimonials/', views.testimonial_page, name='testimonials')]