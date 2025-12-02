# inventory/admin.py
from django.contrib import admin
from .models import *


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = ['name', 'hex_code']
    list_editable = ['hex_code']


@admin.register(Size)
class SizeAdmin(admin.ModelAdmin):
    list_display = ['size', 'description']
    search_fields = ['size']


@admin.register(Shoe)
class ShoeAdmin(admin.ModelAdmin):
    list_display = ['name', 'brand', 'category',
                    'buying_price', 'selling_price']
    list_filter = ['brand', 'category']
    search_fields = ['name', 'brand__name']


@admin.register(ShoeVariant)
class ShoeVariantAdmin(admin.ModelAdmin):
    list_display = ['shoe', 'color', 'size', 'sku']
    list_filter = ['shoe__brand', 'color', 'size']
    search_fields = ['shoe__name', 'sku']


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ['variant', 'quantity',
                    'min_threshold', 'is_low_stock', 'last_restocked']
    list_filter = ['variant__shoe__brand', 'variant__color']
    list_editable = ['quantity', 'min_threshold']
