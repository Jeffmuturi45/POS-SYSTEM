from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from .models import *

# Create your views here.


@login_required
def dashboard(request):
    """Main dashboard with stats"""
    total_shoes = Shoe.objects.count()
    total_variants = ShoeVariant.objects.count()

    # Get low stock items
    low_stock = Stock.objects.filter(quantity__lte=models.F('min_threshold'))

    # Total stock value
    stock_value = Stock.objects.aggregate(
        total_value=Sum(models.F('variant__shoe__buying_price')
                        * models.F('quantity'))
    )['total_value'] or 0

    context = {
        'total_shoes': total_shoes,
        'total_variants': total_variants,
        'low_stock_count': low_stock.count(),
        'stock_value': stock_value,
        'low_stock_items': low_stock.select_related('variant__shoe', 'variant__color', 'variant__size')[:10],
    }
    return render(request, 'dashboard.html', context)


@login_required
def shoe_list(request):
    """List all shoes with search"""
    shoes = Shoe.objects.all().select_related('brand', 'category')

    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        shoes = shoes.filter(
            Q(name__icontains=search_query) |
            Q(brand__name__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    # Filter by brand
    brand_filter = request.GET.get('brand', '')
    if brand_filter:
        shoes = shoes.filter(brand_id=brand_filter)

    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        shoes = shoes.filter(category_id=category_filter)

    brands = Brand.objects.all()
    categories = Category.objects.all()

    context = {
        'shoes': shoes,
        'brands': brands,
        'categories': categories,
        'search_query': search_query,
        'selected_brand': brand_filter,
        'selected_category': category_filter,
    }
    return render(request, 'shoe_list.html', context)


# inventory/views.py - Update shoe_detail view
# inventory/views.py - Updated shoe_detail view
@login_required
def shoe_detail(request, pk):
    """Show shoe details and its variants"""
    shoe = get_object_or_404(
        Shoe.objects.select_related('brand', 'category'), pk=pk)
    variants = ShoeVariant.objects.filter(
        shoe=shoe).select_related('color', 'size', 'stock')

    # PRE-CALCULATE everything in Python (not in template)
    total_stock = sum(variant.stock.quantity for variant in variants)

    # Calculate profit margin manually (since it's a method)
    if shoe.buying_price > 0:
        profit_margin = (
            (shoe.selling_price - shoe.buying_price) / shoe.buying_price) * 100
    else:
        profit_margin = 0

    # Calculate the other values
    stock_value = shoe.buying_price * total_stock
    potential_revenue = shoe.selling_price * total_stock
    potential_profit = (profit_margin / 100) * shoe.buying_price * total_stock

    context = {
        'shoe': shoe,
        'variants': variants,
        'total_stock': total_stock,
        'stock_value': stock_value,
        'potential_revenue': potential_revenue,
        'potential_profit': potential_profit,
        'profit_margin': profit_margin,  # Pass it to template
    }
    return render(request, 'shoe_detail.html', context)


# inventory/views.py - Update shoe_create view
@login_required
def shoe_create(request):
    """Create new shoe (without Django forms)"""
    if request.method == 'POST':
        try:
            # Get data from POST request
            name = request.POST.get('name')
            brand_id = request.POST.get('brand')
            category_id = request.POST.get('category')
            description = request.POST.get('description')
            buying_price = request.POST.get('buying_price')
            selling_price = request.POST.get('selling_price')

            # Validate required fields
            if not all([name, brand_id, category_id, buying_price, selling_price]):
                messages.error(request, "Please fill all required fields")
                return redirect('shoe_create')

            # Create shoe with image handling
            shoe = Shoe(
                name=name,
                brand_id=brand_id,
                category_id=category_id,
                description=description,
                buying_price=buying_price,
                selling_price=selling_price,
            )

            # Handle image upload
            if 'image' in request.FILES:
                shoe.image = request.FILES['image']

            shoe.save()

            messages.success(
                request, f"Shoe '{shoe.name}' created successfully!")
            return redirect('shoe_detail', pk=shoe.pk)

        except Exception as e:
            messages.error(request, f"Error creating shoe: {str(e)}")
            return redirect('shoe_create')

    # GET request - show form
    brands = Brand.objects.all()
    categories = Category.objects.all()

    context = {
        'brands': brands,
        'categories': categories,
    }
    return render(request, 'shoe_create.html', context)


@login_required
def add_variant(request, pk):
    """Add variant to existing shoe"""
    shoe = get_object_or_404(Shoe, pk=pk)

    if request.method == 'POST':
        try:
            color_id = request.POST.get('color')
            size_id = request.POST.get('size')

            if not all([color_id, size_id]):
                messages.error(request, "Please select both color and size")
                return redirect('add_variant', pk=pk)

            # Check if variant already exists
            if ShoeVariant.objects.filter(shoe=shoe, color_id=color_id, size_id=size_id).exists():
                messages.error(request, "This variant already exists!")
                return redirect('add_variant', pk=pk)

            # Create variant
            variant = ShoeVariant.objects.create(
                shoe=shoe,
                color_id=color_id,
                size_id=size_id,
            )

            # Create stock record for this variant
            Stock.objects.create(variant=variant, quantity=0)

            messages.success(request, "Variant added successfully!")
            return redirect('shoe_detail', pk=pk)

        except Exception as e:
            messages.error(request, f"Error adding variant: {str(e)}")
            return redirect('add_variant', pk=pk)

    # GET request
    colors = Color.objects.all()
    sizes = Size.objects.all()

    context = {
        'shoe': shoe,
        'colors': colors,
        'sizes': sizes,
    }
    return render(request, 'add_variant.html', context)


@login_required
def update_stock(request, pk):
    """Update stock quantity for a variant"""
    stock = get_object_or_404(Stock, pk=pk)

    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            quantity = int(request.POST.get('quantity', 0))

            if action == 'add':
                stock.quantity += quantity
                messages.success(request, f"Added {quantity} units to stock")
            elif action == 'remove':
                if quantity > stock.quantity:
                    messages.error(
                        request, "Cannot remove more than available stock")
                    return redirect('shoe_detail', pk=stock.variant.shoe.pk)
                stock.quantity -= quantity
                messages.success(
                    request, f"Removed {quantity} units from stock")
            elif action == 'set':
                stock.quantity = quantity
                messages.success(request, f"Stock set to {quantity} units")

            stock.save()
            return redirect('shoe_detail', pk=stock.variant.shoe.pk)

        except Exception as e:
            messages.error(request, f"Error updating stock: {str(e)}")
            return redirect('shoe_detail', pk=stock.variant.shoe.pk)

    return redirect('shoe_detail', pk=stock.variant.shoe.pk)


@login_required
def stock_list(request):
    """List all stock with filters"""
    stocks = Stock.objects.select_related(
        'variant__shoe__brand',
        'variant__color',
        'variant__size'
    ).all()

    # Filter by low stock
    low_stock_filter = request.GET.get('low_stock', '')
    if low_stock_filter == 'true':
        stocks = stocks.filter(quantity__lte=models.F('min_threshold'))

    # Filter by zero stock
    zero_stock_filter = request.GET.get('zero_stock', '')
    if zero_stock_filter == 'true':
        stocks = stocks.filter(quantity=0)

    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        stocks = stocks.filter(
            Q(variant__shoe__name__icontains=search_query) |
            Q(variant__shoe__brand__name__icontains=search_query) |
            Q(variant__sku__icontains=search_query)
        )

    context = {
        'stocks': stocks,
        'search_query': search_query,
        'low_stock_filter': low_stock_filter,
        'zero_stock_filter': zero_stock_filter,
    }
    return render(request, 'stock_list.html', context)


@login_required
def low_stock(request):
    """Show low stock items only"""
    stocks = Stock.objects.filter(
        quantity__lte=models.F('min_threshold')
    ).select_related(
        'variant__shoe__brand',
        'variant__color',
        'variant__size'
    )

    context = {
        'stocks': stocks,
        'title': 'Low Stock Alert'
    }
    return render(request, 'stock_list.html', context)
