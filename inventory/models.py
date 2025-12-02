from django.db import models
from django.contrib.auth.models import User

# Create your models here.


class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"


class Brand(models.Model):
    name = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='brands/', blank=True, null=True)

    def __str__(self):
        return self.name


class Color(models.Model):
    name = models.CharField(max_length=50)
    hex_code = models.CharField(max_length=7, default='#000000')

    def __str__(self):
        return self.name


class Size(models.Model):
    size = models.CharField(max_length=10)  # 40, 41, 42 or S, M, L
    description = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return self.size


class Shoe(models.Model):
    name = models.CharField(max_length=200)
    brand = models.ForeignKey(
        Brand, on_delete=models.CASCADE, related_name='shoes')
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name='shoes')
    description = models.TextField(blank=True)
    buying_price = models.DecimalField(max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='shoes/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.brand.name} - {self.name}"

    def profit_margin(self):
        if self.buying_price > 0:
            return ((self.selling_price - self.buying_price) / self.buying_price) * 100
        return 0

    # Add a property for template access
    @property
    def profit_margin_percent(self):
        return self.profit_margin()


class ShoeVariant(models.Model):
    shoe = models.ForeignKey(
        Shoe, on_delete=models.CASCADE, related_name='variants')
    color = models.ForeignKey(Color, on_delete=models.CASCADE)
    size = models.ForeignKey(Size, on_delete=models.CASCADE)
    sku = models.CharField(max_length=50, unique=True, blank=True)

    def save(self, *args, **kwargs):
        # Auto-generate SKU if not provided
        if not self.sku:
            self.sku = f"{self.shoe.brand.name[:3]}{self.shoe.id:03d}{self.color.name[:3]}{self.size.size}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.shoe.name} - {self.color.name} - Size {self.size.size}"

    class Meta:
        unique_together = ['shoe', 'color', 'size']


class Stock(models.Model):
    variant = models.OneToOneField(
        ShoeVariant, on_delete=models.CASCADE, related_name='stock')
    quantity = models.IntegerField(default=0)
    min_threshold = models.IntegerField(default=5)
    last_restocked = models.DateTimeField(auto_now=True)
    # Shelf A1, Backroom, etc.
    location = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.variant} - {self.quantity} units"

    def is_low_stock(self):
        return self.quantity <= self.min_threshold

    def status_color(self):
        if self.quantity == 0:
            return "red"
        elif self.is_low_stock():
            return "yellow"
        return "green"
