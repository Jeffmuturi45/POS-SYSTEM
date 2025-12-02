from django.contrib import admin
from .models import Sale, SaleItem

# Register your models here.


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    readonly_fields = ['subtotal']


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['sale_number', 'sale_date', 'customer_name',
                    'total_amount', 'payment_method', 'cashier']
    list_filter = ['sale_date', 'payment_method', 'cashier']
    search_fields = ['sale_number', 'customer_name', 'customer_phone']
    readonly_fields = ['sale_number', 'sale_date', 'change']
    inlines = [SaleItemInline]
    date_hierarchy = 'sale_date'

    fieldsets = (
        ('Sale Information', {
            'fields': ('sale_number', 'sale_date', 'cashier')
        }),
        ('Customer Information', {
            'fields': ('customer_name', 'customer_phone')
        }),
        ('Payment Details', {
            'fields': ('total_amount', 'payment_method', 'amount_tendered', 'discount', 'change', 'mpesa_code')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ['sale', 'variant', 'quantity', 'price_at_sale', 'subtotal']
    list_filter = ['sale__sale_date']
    search_fields = ['variant__shoe__name', 'sale__sale_number']
