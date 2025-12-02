from django.db import models
from django.contrib.auth.models import User
from inventory.models import ShoeVariant
from django.utils import timezone

# Create your models here.


class Sale(models.Model):
    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('mpesa', 'M-Pesa'),
        ('card', 'Credit Card'),
    ]

    sale_number = models.CharField(max_length=20, unique=True)
    customer_name = models.CharField(max_length=100, blank=True)
    customer_phone = models.CharField(max_length=15, blank=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHODS)
    amount_tendered = models.DecimalField(
        max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    change = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    mpesa_code = models.CharField(
        max_length=20, blank=True)  # For M-Pesa verification
    sale_date = models.DateTimeField(auto_now_add=True)
    cashier = models.ForeignKey(User, on_delete=models.PROTECT)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.sale_number} - Ksh {self.total_amount}"

    def save(self, *args, **kwargs):
        if not self.sale_number:
            # Generate sale number: SALE-YYYYMMDD-001
            today = timezone.now().date()
            last_sale_today = Sale.objects.filter(
                sale_date__date=today
            ).order_by('sale_number').last()

            if last_sale_today:
                last_number = int(last_sale_today.sale_number.split('-')[-1])
                new_number = last_number + 1
            else:
                new_number = 1

            self.sale_number = f"SALE-{today.strftime('%Y%m%d')}-{new_number:03d}"

        super().save(*args, **kwargs)

    @property
    def net_total(self):
        return self.total_amount - self.discount

    @property
    def items_count(self):
        return self.items.count()


class SaleItem(models.Model):
    sale = models.ForeignKey(
        Sale, on_delete=models.CASCADE, related_name='items')
    variant = models.ForeignKey(ShoeVariant, on_delete=models.PROTECT)
    quantity = models.IntegerField()
    price_at_sale = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.variant} x{self.quantity}"

    def save(self, *args, **kwargs):
        # Auto-calculate subtotal
        self.subtotal = self.price_at_sale * self.quantity
        super().save(*args, **kwargs)
