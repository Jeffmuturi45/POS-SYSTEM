# inventory/templatetags/inventory_filters.py
from django import template

register = template.Library()


@register.filter
def total_stock(variants):
    """Calculate total stock from variants"""
    return sum(variant.stock.quantity for variant in variants)
