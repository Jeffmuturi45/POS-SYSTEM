from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.db.models import Q
from django.utils import timezone
from inventory.models import ShoeVariant, Stock, Size, Color
from .models import Sale, SaleItem
from decimal import Decimal
import json

# Create your views here.


@login_required
def new_sale(request):
    """Step 1: Show all available variants for sale"""
    # Initialize filter variables
    search_query = request.GET.get('search', '')
    size_filter = request.GET.get('size', '')
    color_filter = request.GET.get('color', '')

    # Get all available variants
    variants = ShoeVariant.objects.filter(
        stock__quantity__gt=0
    ).select_related(
        'shoe',
        'color',
        'size',
        'shoe__brand',
        'stock'
    ).order_by('shoe__name')

    # Apply search filter
    if search_query:
        variants = variants.filter(
            Q(shoe__name__icontains=search_query) |
            Q(shoe__brand__name__icontains=search_query) |
            Q(color__name__icontains=search_query) |
            Q(sku__icontains=search_query)
        )

    # Apply size filter
    if size_filter:
        variants = variants.filter(size_id=size_filter)

    # Apply color filter
    if color_filter:
        variants = variants.filter(color_id=color_filter)

    # Get cart from session
    cart = request.session.get('cart', [])
    cart_items = []
    cart_total = 0

    # Build cart items with proper error handling
    for index, item in enumerate(cart):
        try:
            variant = ShoeVariant.objects.get(id=item['variant_id'])
            subtotal = variant.shoe.selling_price * item['quantity']
            cart_total += subtotal

            cart_items.append({
                'variant': variant,
                'quantity': item['quantity'],
                'subtotal': subtotal,
                'item_id': index,  # Use actual index
            })
        except (ShoeVariant.DoesNotExist, KeyError):
            # Skip invalid items
            continue

    # Get filter options
    sizes = Size.objects.all()
    colors = Color.objects.all()

    context = {
        'variants': variants,
        'cart_items': cart_items,
        'cart_total': cart_total,
        'cart_count': len(cart_items),
        'search_query': search_query,
        'sizes': sizes,
        'colors': colors,
        'selected_size': size_filter,
        'selected_color': color_filter,
    }
    return render(request, 'new_sale.html', context)


@login_required
def add_to_cart(request):
    """Add item to cart in session"""
    if request.method == 'POST':
        variant_id = request.POST.get('variant_id')
        quantity = int(request.POST.get('quantity', 1))

        try:
            variant = ShoeVariant.objects.get(id=variant_id)
            stock = variant.stock

            # Check if enough stock
            if quantity > stock.quantity:
                messages.error(
                    request, f"Only {stock.quantity} units available in stock!")
                return redirect('new_sale')

            # Get or create cart
            cart = request.session.get('cart', [])

            # Check if variant already in cart
            item_found = False
            for item in cart:
                if item['variant_id'] == int(variant_id):
                    new_quantity = item['quantity'] + quantity

                    # Check stock again
                    if new_quantity > stock.quantity:
                        messages.error(
                            request, f"Cannot add {quantity} more. Only {stock.quantity - item['quantity']} additional units available!")
                        return redirect('new_sale')

                    item['quantity'] = new_quantity
                    item_found = True
                    break

            if not item_found:
                cart.append({
                    'variant_id': int(variant_id),
                    'quantity': quantity
                })

            request.session['cart'] = cart
            messages.success(request, f"Added {variant.shoe.name} to cart!")

        except ShoeVariant.DoesNotExist:
            messages.error(request, "Product not found!")

    return redirect('new_sale')


@login_required
def remove_from_cart(request, item_index):
    """Remove item from cart by index"""
    cart = request.session.get('cart', [])

    if 0 <= item_index < len(cart):
        removed_item = cart.pop(item_index)
        request.session['cart'] = cart

        # Get variant name for message
        try:
            variant = ShoeVariant.objects.get(id=removed_item['variant_id'])
            messages.success(
                request, f"Removed {variant.shoe.name} from cart!")
        except:
            messages.success(request, "Item removed from cart!")

    return redirect('new_sale')


@login_required
def update_cart_item(request, item_index):
    """Update quantity of item in cart"""
    if request.method == 'POST':
        cart = request.session.get('cart', [])

        if 0 <= item_index < len(cart):
            new_quantity = int(request.POST.get('quantity', 1))

            if new_quantity < 1:
                return redirect('remove_from_cart', item_index=item_index)

            # Check stock
            variant = ShoeVariant.objects.get(
                id=cart[item_index]['variant_id'])
            if new_quantity > variant.stock.quantity:
                messages.error(
                    request, f"Only {variant.stock.quantity} units available!")
                return redirect('new_sale')

            cart[item_index]['quantity'] = new_quantity
            request.session['cart'] = cart
            messages.success(request, "Cart updated!")

    return redirect('new_sale')


@login_required
def clear_cart(request):
    """Clear entire cart"""
    request.session['cart'] = []
    messages.info(request, "Cart cleared!")
    return redirect('new_sale')


@login_required
def checkout(request):
    """Step 2: Show checkout page with payment options"""
    cart = request.session.get('cart', [])

    if not cart:
        messages.error(request, "Your cart is empty!")
        return redirect('new_sale')

    # Calculate totals
    cart_items = []
    subtotal = 0

    for item in cart:
        variant = ShoeVariant.objects.get(id=item['variant_id'])
        item_subtotal = variant.shoe.selling_price * item['quantity']
        subtotal += item_subtotal

        cart_items.append({
            'variant': variant,
            'quantity': item['quantity'],
            'subtotal': item_subtotal,
        })

    context = {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'cart_count': len(cart_items),
    }
    return render(request, 'checkout.html', context)


@login_required
@transaction.atomic
def process_payment(request):
    """Step 3: Process payment and complete sale"""
    if request.method != 'POST':
        return redirect('checkout')

    cart = request.session.get('cart', [])

    if not cart:
        messages.error(request, "Your cart is empty!")
        return redirect('new_sale')

    try:
        # Get payment details
        payment_method = request.POST.get('payment_method')
        customer_name = request.POST.get('customer_name', '')
        customer_phone = request.POST.get('customer_phone', '')
        discount = Decimal(request.POST.get('discount', 0))
        notes = request.POST.get('notes', '')

        # Calculate totals
        subtotal = 0
        cart_items = []

        for item in cart:
            variant = ShoeVariant.objects.get(id=item['variant_id'])
            item_subtotal = variant.shoe.selling_price * item['quantity']
            subtotal += item_subtotal

            cart_items.append({
                'variant': variant,
                'quantity': item['quantity'],
                'price': variant.shoe.selling_price,
                'subtotal': item_subtotal,
            })

        total = subtotal - discount

        # Validate payment
        if payment_method == 'cash':
            amount_tendered = Decimal(request.POST.get('amount_tendered', 0))

            if amount_tendered < total:
                messages.error(
                    request, f"Insufficient amount! Total is Ksh {total:.2f}")
                return redirect('checkout')

            change = amount_tendered - total
            mpesa_code = ''

        elif payment_method == 'mpesa':
            mpesa_code = request.POST.get('mpesa_code', '')
            if not mpesa_code.strip():
                messages.error(
                    request, "Please enter M-Pesa transaction code!")
                return redirect('checkout')

            amount_tendered = total
            change = 0

        else:  # card
            amount_tendered = total
            change = 0
            mpesa_code = ''

        # Create sale record
        sale = Sale.objects.create(
            customer_name=customer_name,
            customer_phone=customer_phone,
            total_amount=total,
            payment_method=payment_method,
            amount_tendered=amount_tendered,
            discount=discount,
            change=change,
            mpesa_code=mpesa_code,
            cashier=request.user,
            notes=notes,
        )

        # Create sale items and update stock
        for item in cart_items:
            variant = item['variant']
            quantity = item['quantity']

            # Update stock (with check)
            stock = variant.stock
            if stock.quantity < quantity:
                raise ValueError(f"Insufficient stock for {variant.shoe.name}")

            stock.quantity -= quantity
            stock.save()

            # Create sale item
            SaleItem.objects.create(
                sale=sale,
                variant=variant,
                quantity=quantity,
                price_at_sale=item['price'],
                subtotal=item['subtotal']
            )

        # Clear cart
        request.session['cart'] = []

        # Success message
        messages.success(
            request, f"Sale #{sale.sale_number} completed successfully!")

        # Redirect to receipt
        return redirect('receipt', sale_number=sale.sale_number)

    except Exception as e:
        messages.error(request, f"Error processing payment: {str(e)}")
        return redirect('checkout')


@login_required
def receipt(request, sale_number):
    """Display and print receipt"""
    sale = get_object_or_404(Sale.objects.select_related(
        'cashier'), sale_number=sale_number)
    items = sale.items.select_related(
        'variant__shoe', 'variant__color', 'variant__size')

    context = {
        'sale': sale,
        'items': items,
    }
    return render(request, 'receipt.html', context)


@login_required
def today_sales(request):
    """View today's sales"""
    today = timezone.now().date()
    sales = Sale.objects.filter(sale_date__date=today).order_by('-sale_date')

    # Calculate totals
    total_sales = sum(sale.total_amount for sale in sales)
    total_items = sum(sale.items_count for sale in sales)

    context = {
        'sales': sales,
        'today': today,
        'total_sales': total_sales,
        'total_items': total_items,
    }
    return render(request, 'today_sales.html', context)


@login_required
def sale_detail(request, sale_number):
    """View sale details"""
    sale = get_object_or_404(Sale.objects.select_related(
        'cashier'), sale_number=sale_number)
    items = sale.items.select_related(
        'variant__shoe', 'variant__color', 'variant__size')

    context = {
        'sale': sale,
        'items': items,
    }
    return render(request, 'sale_detail.html', context)
