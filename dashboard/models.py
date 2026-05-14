from django.db import models

class ShopSetting(models.Model):

    # Shop Details
    shop_name = models.CharField(max_length=200)
    logo = models.ImageField(upload_to='shop/logo/')
    tagline = models.CharField(max_length=300, blank=True, null=True)
    about_us = models.TextField()

    # Contact Details
    contact_number = models.CharField(max_length=20)
    whatsapp_number = models.CharField(max_length=20)
    email = models.EmailField()
    physical_address = models.TextField()

    # Owner Details
    owner_name = models.CharField(max_length=150)
    owner_photo = models.ImageField(upload_to='shop/owner/', blank=True, null=True)
    owner_message = models.TextField(blank=True, null=True)

    # Social Media
    facebook = models.URLField(blank=True, null=True)
    instagram = models.URLField(blank=True, null=True)
    tiktok = models.URLField(blank=True, null=True)
    youtube = models.URLField(blank=True, null=True)

    # Google Map
    google_map_iframe = models.TextField(blank=True, null=True)

    # ================= NEW FIELDS =================
    pan_number = models.CharField(max_length=50, blank=True, null=True)

    bank_name = models.CharField(max_length=150, blank=True, null=True)
    bank_account_number = models.CharField(max_length=100, blank=True, null=True)

    shop_qr_code = models.ImageField(upload_to='shop/qr/', blank=True, null=True)
    bank_qr_code = models.ImageField(upload_to='shop/bank_qr/', blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.shop_name