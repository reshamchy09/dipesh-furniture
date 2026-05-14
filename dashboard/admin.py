from django.contrib import admin
from .models import ShopSetting


@admin.register(ShopSetting)
class ShopSettingAdmin(admin.ModelAdmin):

    list_display = [
        'shop_name',
        'contact_number',
        'email',
        'owner_name'
    ]