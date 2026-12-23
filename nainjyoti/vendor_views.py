import json
from decimal import Decimal
from datetime import timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum, Count, Q, Avg
from django.utils import timezone
from django.http import HttpResponseRedirect
from django.urls import reverse

from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

from .models import (
    VendorProfile, Category, Product, ProductVariant, Order, OrderItem,
    OrderRequest, Notification, OrderStatusHistory, VendorEarning, VendorPayout,
    StockLog, ShadowfaxShipment
)
from .api_views import (
    _get_vendor_balance_summary,
    _sync_master_order_status,
    _notify_customer_order_status,
)


def _paginate_queryset(request, queryset, default_page_size=10):
    """
    Standard pagination helper for Vendor Dashboard tables.
    Preserves all active filters and URL parameters across page navigation.
    """
    try:
        page_size = int(request.GET.get('page_size', default_page_size))
        if page_size not in [5, 10, 15, 20, 25, 50, 100]:
            page_size = default_page_size
    except (ValueError, TypeError):
        page_size = default_page_size

    paginator = Paginator(queryset, page_size)
    page_number = request.GET.get('page', 1)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages if paginator.num_pages > 0 else 1)

    query_params = request.GET.copy()
    if 'page' in query_params:
        query_params.pop('page')
    if 'page_size' in query_params:
        query_params.pop('page_size')
    querystring = query_params.urlencode()
    if querystring:
        querystring = f"&{querystring}"

    raw_elided = paginator.get_elided_page_range(number=page_obj.number, on_each_side=1, on_ends=1)
    elided_page_range = [num if isinstance(num, int) else '...' for num in raw_elided]

    return {
        'page_obj': page_obj,
        'paginator': paginator,
        'page_items': page_obj.object_list,
        'querystring': querystring,
        'elided_page_range': elided_page_range,
        'total_count': paginator.count,
        'page_size': page_size,
    }


def _get_dashboard_vendor(request):
    """
    Retrieves the authenticated vendor.
    Returns only the approved vendor attached to the authenticated session.
    Never falls back to another merchant, which would violate tenant isolation.
    """
    if not hasattr(request, "user") or not request.user.is_authenticated:
        return None
    if not request.user.is_active or not hasattr(request.user, "vendor_profile"):
        return None
    vendor = request.user.vendor_profile
    return vendor if vendor.status == "APPROVED" else None


# =============================================================================
# 1. Vendor Main Dashboard
# =============================================================================

def vendor_dashboard(request):
    """
    Dynamic Vendor Dashboard Overview with real metrics, 7-day sales chart,
    store snapshot, and recent orders.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        messages.error(request, "Please log in to your vendor account.")
        return redirect("login")

    # 1. Core KPIs
    vendor_items = OrderItem.objects.filter(vendor=vendor)
    order_ids = vendor_items.values_list('order_id', flat=True).distinct()
    orders_qs = Order.objects.filter(id__in=order_ids)
    
    total_orders_count = orders_qs.count()
    gross_sales = float(vendor_items.aggregate(total=Sum('total_price'))['total'] or 0.0)

    products_qs = Product.objects.filter(vendor=vendor)
    products_count = products_qs.count()
    low_stock_count = products_qs.filter(stock_quantity__lte=10, stock_quantity__gt=0).count()
    out_of_stock_count = products_qs.filter(stock_quantity=0).count()
    in_stock_count = products_qs.filter(stock_quantity__gt=10).count()

    # Balance Summary
    bal_summary = _get_vendor_balance_summary(vendor)
    available_balance = bal_summary['available_balance']

    # 2. 7-Day Performance Chart Data
    now = timezone.now()
    chart_days = []
    max_day_sales = 1.0

    day_sales_raw = []
    for i in range(6, -1, -1):
        day_date = (now - timedelta(days=i)).date()
        day_label = day_date.strftime("%a")
        
        day_items = vendor_items.filter(order__created_at__date=day_date)
        day_val = float(day_items.aggregate(total=Sum('total_price'))['total'] or 0.0)
        day_sales_raw.append((day_label, day_val))
        if day_val > max_day_sales:
            max_day_sales = day_val

    for day_label, day_val in day_sales_raw:
        # Scale to max height of 95%
        height_pct = max(18, min(int((day_val / max_day_sales) * 95), 95)) if day_val > 0 else 14
        chart_days.append({
            'label': day_label,
            'value': day_val,
            'height': height_pct,
            'alt_height': max(12, int(height_pct * 0.75))
        })

    # 3. Store Snapshot
    in_stock_pct = int((in_stock_count / products_count * 100)) if products_count > 0 else 100
    delivered_orders = orders_qs.filter(status='DELIVERED').count()
    non_cancelled = orders_qs.exclude(status='CANCELLED').count()
    fulfillment_rate = round((delivered_orders / non_cancelled * 100), 1) if non_cancelled > 0 else 100.0
    avg_order_value = round((gross_sales / total_orders_count), 2) if total_orders_count > 0 else 0.0

    # 4. Recent Orders (Latest 5)
    recent_orders = orders_qs.order_by('-created_at')[:5]
    recent_orders_data = []
    for ord_obj in recent_orders:
        ord_items = ord_obj.items.filter(vendor=vendor)
        ord_subtotal = sum(float(item.total_price) for item in ord_items)
        recent_orders_data.append({
            'order': ord_obj,
            'subtotal': ord_subtotal,
            'item_count': ord_items.count()
        })

    context = {
        'vendor': vendor,
        'gross_sales': gross_sales,
        'total_orders': total_orders_count,
        'products_count': products_count,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
        'in_stock_count': in_stock_count,
        'in_stock_pct': in_stock_pct,
        'available_balance': available_balance,
        'chart_days': chart_days,
        'fulfillment_rate': fulfillment_rate,
        'avg_order_value': avg_order_value,
        'recent_orders_data': recent_orders_data,
        'bal_summary': bal_summary,
    }
    return render(request, "vendor/index.html", context)


# =============================================================================
# 2. Vendor Products Management
# =============================================================================

def vendor_products(request):
    """
    List and manage vendor products with search and category filtering.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    products = Product.objects.filter(vendor=vendor).select_related('category').prefetch_related('variants').order_by('-id')

    # Search filter
    search_query = request.GET.get('q', '').strip()
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(sku__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    # Category filter
    category_id = request.GET.get('category')
    if category_id and category_id.isdigit():
        products = products.filter(category_id=int(category_id))

    # Status filter
    status_filter = request.GET.get('status', '').strip().upper()
    if status_filter and status_filter != 'ALL':
        products = products.filter(status=status_filter)

    categories = Category.objects.filter(status='ACTIVE').filter(
        Q(vendor=vendor) | Q(vendor__isnull=True)
    ).order_by('name')

    total_count = Product.objects.filter(vendor=vendor).count()
    in_stock_count = Product.objects.filter(vendor=vendor, stock_quantity__gt=10).count()
    low_stock_count = Product.objects.filter(vendor=vendor, stock_quantity__lte=10, stock_quantity__gt=0).count()
    out_of_stock_count = Product.objects.filter(vendor=vendor, stock_quantity=0).count()

    # Paginate products
    p_data = _paginate_queryset(request, products, default_page_size=10)

    context = {
        'vendor': vendor,
        'products': p_data['page_items'],
        'page_obj': p_data['page_obj'],
        'paginator': p_data['paginator'],
        'querystring': p_data['querystring'],
        'elided_page_range': p_data['elided_page_range'],
        'page_size': p_data['page_size'],
        'filtered_count': p_data['total_count'],
        'categories': categories,
        'total_count': total_count,
        'in_stock_count': in_stock_count,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
        'search_query': search_query,
        'selected_category': int(category_id) if category_id and category_id.isdigit() else None,
        'selected_status': status_filter,
    }
    return render(request, "vendor/products.html", context)


def vendor_product_add(request):
    """
    Add a new product to the vendor's catalog.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    categories = Category.objects.filter(status='ACTIVE').filter(
        Q(vendor=vendor) | Q(vendor__isnull=True)
    ).order_by('name')

    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        sku = request.POST.get('sku', '').strip()
        category_id = request.POST.get('category_id')
        price_raw = request.POST.get('price', '').strip()
        stock_raw = request.POST.get('stock_quantity', '0').strip()
        description = request.POST.get('description', '').strip()
        uploaded_image = request.FILES.get('image')
        image_url = request.POST.get('image_url', '').strip()

        if not name:
            messages.error(request, "Product name is required.")
            return render(request, "vendor/product-form.html", {'vendor': vendor, 'categories': categories, 'is_edit': False})

        try:
            price = Decimal(price_raw)
            stock_qty = int(stock_raw)
        except Exception:
            messages.error(request, "Invalid price or stock quantity value.")
            return render(request, "vendor/product-form.html", {'vendor': vendor, 'categories': categories, 'is_edit': False})

        category = Category.objects.filter(id=category_id).filter(
            Q(vendor=vendor) | Q(vendor__isnull=True)
        ).first() if category_id and category_id.isdigit() else None

        # Auto-generate SKU if blank
        if not sku:
            import random
            sku = f"PROD-{random.randint(100000, 999999)}"

        product = Product.objects.create(
            vendor=vendor,
            category=category,
            name=name,
            sku=sku,
            price=price,
            stock_quantity=stock_qty,
            description=description,
            image=uploaded_image if uploaded_image else (image_url if image_url else None),
            status='ACTIVE',
            is_approved=False
        )

        # Log initial stock
        if stock_qty > 0:
            StockLog.objects.create(
                product=product,
                vendor=vendor,
                movement_type='RESTOCK',
                quantity_changed=stock_qty,
                previous_stock=0,
                new_stock=stock_qty,
                reason="Initial product creation stock",
                reference_id=f"INIT-{product.id}"
            )

        messages.success(request, f"Product '{product.name}' (SKU: {product.sku}) submitted for admin approval!")
        return redirect("vendor_products")

    return render(request, "vendor/product-form.html", {
        'vendor': vendor,
        'categories': categories,
        'is_edit': False,
        'product': None
    })


def vendor_product_edit(request, product_id):
    """
    Edit an existing vendor product.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    product = get_object_or_404(Product, id=product_id, vendor=vendor)
    categories = Category.objects.filter(status='ACTIVE').filter(
        Q(vendor=vendor) | Q(vendor__isnull=True)
    ).order_by('name')

    if request.method == "POST":
        product.name = request.POST.get('name', '').strip() or product.name
        product.sku = request.POST.get('sku', '').strip() or product.sku
        category_id = request.POST.get('category_id')
        if category_id and category_id.isdigit():
            product.category = Category.objects.filter(id=int(category_id)).filter(
                Q(vendor=vendor) | Q(vendor__isnull=True)
            ).first()

        try:
            product.price = Decimal(request.POST.get('price', str(product.price)))
            if not product.has_variants:
                old_stock = product.stock_quantity
                new_stock = int(request.POST.get('stock_quantity', str(product.stock_quantity)))
                if new_stock != old_stock:
                    diff = new_stock - old_stock
                    product.stock_quantity = new_stock
                    StockLog.objects.create(
                        product=product,
                        vendor=vendor,
                        movement_type='CORRECTION',
                        quantity_changed=diff,
                        previous_stock=old_stock,
                        new_stock=new_stock,
                        reason="Product edit stock correction",
                        reference_id=f"EDIT-{product.id}"
                    )
            else:
                product.sync_variant_inventory()
        except Exception:
            pass

        product.description = request.POST.get('description', '').strip()
        
        # Handle file upload or image url
        if request.FILES.get('image'):
            product.image = request.FILES['image']
        elif request.POST.get('image_url'):
            product.image = request.POST.get('image_url').strip()

        status_val = request.POST.get('status', '').strip().upper()
        if status_val in ['ACTIVE', 'INACTIVE']:
            product.status = status_val

        product.save()
        messages.success(request, f"Product '{product.name}' updated successfully!")
        return redirect("vendor_products")

    return render(request, "vendor/product-form.html", {
        'vendor': vendor,
        'categories': categories,
        'is_edit': True,
        'product': product
    })


def vendor_product_delete(request, product_id):
    """
    Delete a vendor product.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    if request.method == "POST":
        product = get_object_or_404(Product, id=product_id, vendor=vendor)
        # Check if order items exist
        if product.order_items.exists():
            product.status = 'INACTIVE'
            product.save()
            messages.warning(request, f"Product '{product.name}' has associated orders and was marked INACTIVE instead of deleted.")
        else:
            name = product.name
            product.delete()
            messages.success(request, f"Product '{name}' deleted successfully.")

    return redirect("vendor_products")


# =============================================================================
# 3. Vendor Orders Management
# =============================================================================

def vendor_orders(request):
    """
    Orders list for vendor with search, status filters, and action tools.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    vendor_items = OrderItem.objects.filter(vendor=vendor)
    order_ids = vendor_items.values_list('order_id', flat=True).distinct()
    orders_qs = Order.objects.filter(id__in=order_ids).order_by('-created_at')

    # Status counts
    counts = {
        'ALL': orders_qs.count(),
        'PENDING': orders_qs.filter(status='PENDING').count(),
        'CONFIRMED': orders_qs.filter(status='CONFIRMED').count(),
        'PROCESSING': orders_qs.filter(status='PROCESSING').count(),
        'SHIPPED': orders_qs.filter(status='SHIPPED').count(),
        'DELIVERED': orders_qs.filter(status='DELIVERED').count(),
        'CANCELLED': orders_qs.filter(status='CANCELLED').count(),
    }

    # Search filter
    search_q = request.GET.get('q', '').strip()
    if search_q:
        orders_qs = orders_qs.filter(
            Q(order_number__icontains=search_q) |
            Q(customer_name__icontains=search_q) |
            Q(customer_phone__icontains=search_q) |
            Q(shipping_city__icontains=search_q)
        )

    # Status filter
    status_filter = request.GET.get('status', '').strip().upper()
    if status_filter and status_filter != 'ALL':
        orders_qs = orders_qs.filter(status=status_filter)

    p_data = _paginate_queryset(request, orders_qs, default_page_size=10)

    orders_data = []
    for ord_obj in p_data['page_items']:
        items = ord_obj.items.filter(vendor=vendor)
        subtotal = sum(float(it.total_price) for it in items)
        sfx_shipment = ShadowfaxShipment.objects.filter(
            order=ord_obj,
            vendor=vendor,
        ).order_by('-created_at').first()
        orders_data.append({
            'order': ord_obj,
            'items': items,
            'item_count': items.count(),
            'subtotal': subtotal,
            'shadowfax_shipment': sfx_shipment,
        })

    context = {
        'vendor': vendor,
        'orders_data': orders_data,
        'page_obj': p_data['page_obj'],
        'paginator': p_data['paginator'],
        'querystring': p_data['querystring'],
        'elided_page_range': p_data['elided_page_range'],
        'page_size': p_data['page_size'],
        'counts': counts,
        'current_status': status_filter or 'ALL',
        'search_query': search_q,
    }
    return render(request, "vendor/orders.html", context)


def vendor_order_detail(request, order_id):
    """
    Detailed Order View with item breakdown, customer info, delivery address,
    and status change timeline.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    order = get_object_or_404(Order, id=order_id)
    items = order.items.filter(vendor=vendor)
    if not items.exists():
        messages.error(request, "Access denied. This order does not contain products from your store.")
        return redirect("vendor_orders")

    subtotal = sum(float(it.total_price) for it in items)
    history = OrderStatusHistory.objects.filter(order=order).order_by('-created_at')
    shadowfax_shipment = ShadowfaxShipment.objects.filter(order=order, vendor=vendor).order_by('-created_at').first()

    context = {
        'vendor': vendor,
        'order': order,
        'items': items,
        'subtotal': subtotal,
        'history': history,
        'shadowfax_shipment': shadowfax_shipment,
        'allowed_statuses': ['CONFIRMED', 'PROCESSING', 'SHIPPED', 'DELIVERED', 'CANCELLED']
    }
    return render(request, "vendor/order_detail.html", context)


def vendor_order_shadowfax_book(request, order_id):
    """Book or cancel a Shadowfax shipment directly from Vendor Orders / Order Detail."""
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    next_url = request.POST.get('next', '').strip()
    if request.method == "POST":
        order = get_object_or_404(Order, id=order_id)
        vendor_items = order.items.filter(vendor=vendor)
        if not vendor_items.exists():
            messages.error(request, "Access denied.")
            return redirect("vendor_orders")

        action = request.POST.get('action', 'create').strip().lower()
        from . import shadowfax
        try:
            if action == 'cancel':
                shipment = ShadowfaxShipment.objects.filter(order=order, vendor=vendor).exclude(status='CANCELLED').order_by('-created_at').first()
                if not shipment:
                    messages.error(request, "No active Shadowfax shipment found to cancel.")
                else:
                    shadowfax.cancel_shipment(shipment, cancel_remarks="Cancelled from Seller Console")
                    messages.success(request, f"Shadowfax shipment {shipment.awb_number} cancelled.")
            elif action == 'sync':
                shipment = ShadowfaxShipment.objects.filter(order=order, vendor=vendor).exclude(status='FAILED').order_by('-created_at').first()
                if not shipment:
                    messages.error(request, "No Shadowfax shipment found to sync.")
                else:
                    track_data = shadowfax.track_shipment(shipment)
                    shipment.refresh_from_db()
                    mapped_order_status = None
                    if track_data.get('raw') and isinstance(track_data['raw'], dict):
                        od = track_data['raw'].get('order_details') or {}
                        _, mapped_order_status = shadowfax.map_shadowfax_status(od.get('status') or '')
                    if mapped_order_status and mapped_order_status != order.status:
                        old_st = order.status
                        now = timezone.now()
                        for it in vendor_items:
                            it.status = mapped_order_status
                            if mapped_order_status == 'SHIPPED' and not it.dispatch_date:
                                it.dispatch_date = now
                            elif mapped_order_status == 'DELIVERED' and not it.delivery_date:
                                it.delivery_date = now
                            it.save()
                        order.status = _sync_master_order_status(order, mapped_order_status)
                        if order.status == 'DELIVERED' and order.payment_method == 'COD':
                            order.payment_status = 'PAID'
                        order.save()
                        OrderStatusHistory.objects.create(
                            order=order,
                            vendor=vendor,
                            old_status=old_st,
                            new_status=mapped_order_status,
                            notes=f"Auto-synced from Shadowfax (AWB: {shipment.awb_number}).",
                        )
                        messages.success(request, f"Synced from Shadowfax: {shipment.get_status_display()} (Order → {order.status}).")
                    else:
                        messages.info(request, f"Shadowfax status is up to date: {shipment.get_status_display()} (AWB: {shipment.awb_number}).")
            else:
                shipment_type = request.POST.get('shipment_type', 'FORWARD').strip().upper()
                shipment, created = shadowfax.create_shipment(order, vendor, vendor_items, shipment_type=shipment_type)
                if created:
                    messages.success(request, f"Shadowfax shipment booked! AWB: {shipment.awb_number}")
                else:
                    messages.info(request, f"Shadowfax shipment already exists (AWB: {shipment.awb_number}).")
        except shadowfax.ShadowfaxError as err:
            messages.error(request, f"Shadowfax error: {err.message}")

    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect("vendor_order_detail", order_id=order_id)


def vendor_order_update_status(request, order_id):
    """
    Update order status directly from vendor dashboard.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    if request.method == "POST":
        order = get_object_or_404(Order, id=order_id)
        vendor_items = order.items.filter(vendor=vendor)
        if not vendor_items.exists():
            messages.error(request, "Access denied.")
            return redirect("vendor_orders")

        new_status = request.POST.get('status', '').strip().upper()
        courier_name = request.POST.get('courier_name', '').strip()
        tracking_number = request.POST.get('tracking_number', '').strip()
        book_shadowfax = request.POST.get('book_shadowfax') in ('1', 'true', 'on', 'yes')
        notes = request.POST.get('notes', '').strip()

        valid_statuses = ['CONFIRMED', 'PROCESSING', 'SHIPPED', 'DELIVERED', 'CANCELLED', 'RETURNED']
        if new_status not in valid_statuses:
            messages.error(request, f"Invalid order status '{new_status}'.")
            return redirect(request.META.get('HTTP_REFERER', 'vendor_orders'))

        should_book_sfx = (
            new_status in ['CONFIRMED', 'PROCESSING', 'SHIPPED']
            and not tracking_number
            and (book_shadowfax or courier_name.lower() == 'shadowfax')
        )
        if should_book_sfx:
            from . import shadowfax
            try:
                sfx_shipment, _ = shadowfax.create_shipment(order, vendor, vendor_items, shipment_type='FORWARD')
                courier_name = 'Shadowfax'
                tracking_number = sfx_shipment.awb_number
            except shadowfax.ShadowfaxError as sfx_err:
                messages.error(request, f"Shadowfax booking failed: {sfx_err.message}")
                return redirect(request.META.get('HTTP_REFERER', 'vendor_orders'))

        old_status = order.status
        now = timezone.now()
        previous_item_statuses = {it.id: it.status for it in vendor_items}

        # Update vendor items
        for it in vendor_items:
            it.status = new_status
            if courier_name:
                it.courier_name = courier_name
            if tracking_number:
                it.tracking_number = tracking_number
            if new_status == 'DELIVERED' and not it.delivery_date:
                it.delivery_date = now
            elif new_status == 'SHIPPED' and not it.dispatch_date:
                it.dispatch_date = now
            it.save()

        order.status = _sync_master_order_status(order, new_status)
        if order.status == 'DELIVERED' and order.payment_method == 'COD':
            order.payment_status = 'PAID'
        order.save()

        # History log
        OrderStatusHistory.objects.create(
            order=order,
            vendor=vendor,
            old_status=old_status,
            new_status=new_status,
            notes=notes or f"Status changed from {old_status} to {new_status} via Seller Console."
        )

        if new_status == 'DELIVERED':
            for it in vendor_items:
                earning, created = VendorEarning.objects.get_or_create(
                    vendor=vendor,
                    order=order,
                    order_item=it,
                    defaults={
                        'gross_amount': it.total_price,
                        'commission_rate': it.commission_rate,
                        'commission_amount': it.commission_amount,
                        'net_amount': it.vendor_unit_price * it.quantity,
                        'status': 'AVAILABLE',
                        'cleared_at': now,
                    },
                )
                if not created:
                    earning.status = 'AVAILABLE'
                    earning.cleared_at = now
                    earning.save()
        elif new_status == 'CANCELLED':
            for it in vendor_items:
                if previous_item_statuses.get(it.id) == 'CANCELLED':
                    continue
                if it.variant:
                    prev_st = it.variant.stock_quantity
                    it.variant.stock_quantity = prev_st + it.quantity
                    it.variant.save()
                    StockLog.objects.create(
                        product=it.product,
                        variant=it.variant,
                        vendor=vendor,
                        movement_type='RETURN',
                        quantity_changed=it.quantity,
                        previous_stock=prev_st,
                        new_stock=it.variant.stock_quantity,
                        reason=f"Order {order.order_number} cancelled; {it.quantity} variant units returned to inventory",
                        reference_id=order.order_number,
                    )
                elif it.product:
                    prev_st = it.product.stock_quantity
                    it.product.stock_quantity = prev_st + it.quantity
                    it.product.save()
                    StockLog.objects.create(
                        product=it.product,
                        vendor=vendor,
                        movement_type='RETURN',
                        quantity_changed=it.quantity,
                        previous_stock=prev_st,
                        new_stock=it.product.stock_quantity,
                        reason=f"Order {order.order_number} cancelled; {it.quantity} units returned to inventory",
                        reference_id=order.order_number,
                    )
                VendorEarning.objects.filter(order=order, order_item=it).update(status='REFUNDED')
        elif new_status == 'RETURNED':
            VendorEarning.objects.filter(order=order, order_item__in=vendor_items).update(status='REFUNDED')

        if old_status != new_status:
            _notify_customer_order_status(
                order,
                new_status,
                vendor_name=vendor.business_name,
                courier_name=courier_name,
                tracking_number=tracking_number,
            )

        messages.success(request, f"Order #{order.order_number} status updated to {new_status}!")

    return redirect(request.META.get('HTTP_REFERER', 'vendor_orders'))


# =============================================================================
# 4. Vendor Inventory Management
# =============================================================================

def vendor_inventory(request):
    """
    Inventory and stock tracking with low-stock alerts, valuation, and quick adjustments.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    all_products = Product.objects.filter(vendor=vendor).select_related('category').prefetch_related('variants').order_by('stock_quantity')

    total_skus = all_products.count()
    low_stock_count = all_products.filter(stock_quantity__lte=10, stock_quantity__gt=0).count()
    out_of_stock_count = all_products.filter(stock_quantity=0).count()
    total_valuation = sum(p.stock_valuation for p in all_products)

    # Search filter if provided
    search_q = request.GET.get('q', '').strip()
    products_qs = all_products
    if search_q:
        products_qs = products_qs.filter(
            Q(name__icontains=search_q) |
            Q(sku__icontains=search_q)
        )

    p_data = _paginate_queryset(request, products_qs, default_page_size=10)

    # Recent stock logs
    recent_logs = StockLog.objects.filter(vendor=vendor).select_related('product', 'variant').order_by('-created_at')[:15]

    context = {
        'vendor': vendor,
        'products': p_data['page_items'],
        'page_obj': p_data['page_obj'],
        'paginator': p_data['paginator'],
        'querystring': p_data['querystring'],
        'elided_page_range': p_data['elided_page_range'],
        'page_size': p_data['page_size'],
        'total_skus': total_skus,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
        'total_valuation': total_valuation,
        'recent_logs': recent_logs,
        'search_query': search_q,
    }
    return render(request, "vendor/inventory.html", context)


def vendor_stock_adjust(request, product_id):
    """
    Inline restock or stock adjustment modal handler.
    Supports adjusting base product or specific variant.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    if request.method == "POST":
        product = get_object_or_404(Product, id=product_id, vendor=vendor)
        movement_type = request.POST.get('movement_type', 'RESTOCK').strip().upper()
        qty_change_raw = request.POST.get('quantity', '0').strip()
        reason = request.POST.get('reason', '').strip()
        variant_id = request.POST.get('variant_id')

        try:
            qty_change = int(qty_change_raw)
        except ValueError:
            messages.error(request, "Invalid quantity.")
            return redirect("vendor_inventory")

        variant = None
        if variant_id and str(variant_id).isdigit():
            variant = ProductVariant.objects.filter(id=int(variant_id), product=product).first()
        elif product.has_variants:
            variant = product.variants.filter(is_active=True).first() or product.variants.first()

        target = variant or product
        if movement_type in ['DAMAGE', 'SALE']:
            actual_change = -abs(qty_change)
        else:
            actual_change = abs(qty_change)

        old_stock = target.stock_quantity
        new_stock = max(0, old_stock + actual_change)
        target.stock_quantity = new_stock
        target.save()

        if variant:
            product.sync_variant_inventory()
            product.refresh_from_db()

        StockLog.objects.create(
            product=product,
            variant=variant,
            vendor=vendor,
            movement_type=movement_type,
            quantity_changed=actual_change,
            previous_stock=old_stock,
            new_stock=new_stock,
            reason=reason or f"Stock updated via Vendor Dashboard ({movement_type})",
            reference_id=f"WEB-{timezone.now().strftime('%Y%m%d%H%M')}"
        )

        item_label = f"variant '{variant.title}'" if variant else f"'{product.name}'"
        messages.success(request, f"Stock for {item_label} adjusted by {actual_change:+d}. New stock: {new_stock} units.")

    return redirect("vendor_inventory")


# =============================================================================
# 5. Vendor Earnings Overview
# =============================================================================

def vendor_earnings(request):
    """
    Financial analytics, platform fee transparency, and order earnings ledger.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    bal_summary = _get_vendor_balance_summary(vendor)
    earnings_qs = VendorEarning.objects.filter(vendor=vendor).select_related('order').order_by('-created_at')
    p_data = _paginate_queryset(request, earnings_qs, default_page_size=10)

    context = {
        'vendor': vendor,
        'bal_summary': bal_summary,
        'earnings_records': p_data['page_items'],
        'page_obj': p_data['page_obj'],
        'paginator': p_data['paginator'],
        'querystring': p_data['querystring'],
        'elided_page_range': p_data['elided_page_range'],
        'page_size': p_data['page_size'],
    }
    return render(request, "vendor/earnings.html", context)


# =============================================================================
# 6. Vendor Withdrawals / Settlements
# =============================================================================

def vendor_withdrawals(request):
    """
    Payout requests and settlement disbursement history.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    bal_summary = _get_vendor_balance_summary(vendor)
    payouts_qs = VendorPayout.objects.filter(vendor=vendor).order_by('-requested_at')
    p_data = _paginate_queryset(request, payouts_qs, default_page_size=10)

    context = {
        'vendor': vendor,
        'bal_summary': bal_summary,
        'payouts': p_data['page_items'],
        'page_obj': p_data['page_obj'],
        'paginator': p_data['paginator'],
        'querystring': p_data['querystring'],
        'elided_page_range': p_data['elided_page_range'],
        'page_size': p_data['page_size'],
    }
    return render(request, "vendor/withdrawals.html", context)


def vendor_payout_request(request):
    """
    Handle payout request from web dashboard.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    if request.method == "POST":
        amount_raw = request.POST.get('amount', '').strip()
        notes = request.POST.get('notes', '').strip()

        try:
            amount = Decimal(amount_raw)
            if amount <= 0:
                messages.error(request, "Withdrawal amount must be greater than zero.")
                return redirect("vendor_withdrawals")
        except Exception:
            messages.error(request, "Invalid withdrawal amount format.")
            return redirect("vendor_withdrawals")

        bal_summary = _get_vendor_balance_summary(vendor)
        avail = Decimal(str(bal_summary['available_balance']))

        if amount > avail:
            messages.error(request, f"Requested amount ₹{amount:.2f} exceeds your current available balance of ₹{avail:.2f}.")
            return redirect("vendor_withdrawals")

        if not vendor.bank_name or not vendor.account_number or not vendor.ifsc_code:
            messages.error(request, "Bank details incomplete. Please update your bank details in Store Settings before requesting a payout.")
            return redirect("vendor_settings")

        payout = VendorPayout.objects.create(
            vendor=vendor,
            amount=amount,
            bank_name=vendor.bank_name,
            account_number=vendor.account_number,
            ifsc_code=vendor.ifsc_code,
            status='PENDING',
            admin_notes=notes
        )

        messages.success(request, f"Withdrawal request #{payout.payout_number} for ₹{amount:.2f} submitted successfully! Funds will be credited after bank batch processing.")

    return redirect("vendor_withdrawals")


# =============================================================================
# 7. Vendor Store & Bank Settings
# =============================================================================

def vendor_settings(request):
    """
    Vendor store profile, banking information, and API access token.
    """
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    if request.method == "POST":
        action = request.POST.get('action')

        if action == 'regenerate_token':
            vendor.generate_new_token()
            messages.success(request, "New API Bearer Token generated successfully!")
            return redirect("vendor_settings")

        # Update profile
        vendor.business_name = request.POST.get('business_name', '').strip() or vendor.business_name
        vendor.owner_name = request.POST.get('owner_name', '').strip() or vendor.owner_name
        vendor.phone = request.POST.get('phone', '').strip() or vendor.phone
        vendor.address = request.POST.get('address', '').strip()
        vendor.city = request.POST.get('city', '').strip()
        vendor.state = request.POST.get('state', '').strip()
        vendor.pincode = request.POST.get('pincode', '').strip()
        vendor.store_description = request.POST.get('store_description', '').strip()

        # Banking
        vendor.bank_name = request.POST.get('bank_name', '').strip() or vendor.bank_name
        vendor.account_number = request.POST.get('account_number', '').strip() or vendor.account_number
        vendor.ifsc_code = request.POST.get('ifsc_code', '').strip().upper() or vendor.ifsc_code

        vendor.save()
        messages.success(request, "Store profile and bank information updated successfully!")
        return redirect("vendor_settings")

    return render(request, "vendor/settings.html", {'vendor': vendor})


# =============================================================================
# 8. Vendor Categories Management (Strictly Scoped to Owning Vendor)
# =============================================================================

def vendor_categories(request):
    """List categories owned by the authenticated vendor only."""
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip().upper()
    categories_qs = Category.objects.filter(vendor=vendor).order_by('name')
    if search_query:
        categories_qs = categories_qs.filter(
            Q(name__icontains=search_query) | Q(description__icontains=search_query)
        )
    if status_filter in ['ACTIVE', 'INACTIVE']:
        categories_qs = categories_qs.filter(status=status_filter)

    p_data = _paginate_queryset(request, categories_qs, default_page_size=10)
    return render(request, "vendor/categories.html", {
        'vendor': vendor,
        'categories': p_data['page_items'],
        'page_obj': p_data['page_obj'],
        'paginator': p_data['paginator'],
        'querystring': p_data['querystring'],
        'elided_page_range': p_data['elided_page_range'],
        'page_size': p_data['page_size'],
        'total_categories': p_data['total_count'],
        'search_query': search_query,
        'status_filter': status_filter,
    })


def vendor_category_form(request, category_id=None):
    """Create or edit a category owned by the authenticated vendor."""
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    category = None
    if category_id:
        category = get_object_or_404(Category, id=category_id, vendor=vendor)

    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        status_val = request.POST.get('status', 'ACTIVE').strip().upper()
        if status_val not in ['ACTIVE', 'INACTIVE']:
            status_val = 'ACTIVE'

        if not name:
            messages.error(request, "Category name is required.")
            return render(request, "vendor/category-form.html", {
                'vendor': vendor,
                'category': category,
                'is_edit': category is not None,
            })

        dup_qs = Category.objects.filter(vendor=vendor, name__iexact=name)
        if category:
            dup_qs = dup_qs.exclude(id=category.id)
        if dup_qs.exists():
            messages.error(request, f"You already have a category named '{name}'.")
            return render(request, "vendor/category-form.html", {
                'vendor': vendor,
                'category': category,
                'is_edit': category is not None,
            })

        if not category:
            category = Category(vendor=vendor, name=name, description=description, status=status_val)
        else:
            category.name = name
            category.description = description
            category.status = status_val

        if request.FILES.get('image'):
            category.image = request.FILES['image']
        elif request.POST.get('remove_image') in ['1', 'true', 'on']:
            category.image = None

        category.save()
        messages.success(request, f"Category '{category.name}' saved successfully!")
        return redirect("vendor_categories")

    return render(request, "vendor/category-form.html", {
        'vendor': vendor,
        'category': category,
        'is_edit': category is not None,
    })


def vendor_category_delete(request, category_id):
    """Delete a category owned by the authenticated vendor."""
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    if request.method == "POST":
        category = get_object_or_404(Category, id=category_id, vendor=vendor)
        cat_name = category.name
        category.delete()
        messages.success(request, f"Category '{cat_name}' deleted successfully.")
    return redirect("vendor_categories")


# =============================================================================
# 9. Returns & Cancellations Console
# =============================================================================
def vendor_order_requests(request):
    """Review cancellation and return requests for orders belonging to this vendor."""
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    base_qs = OrderRequest.objects.filter(
        Q(order_item__vendor=vendor)
        | Q(order_item__isnull=True, order__items__vendor=vendor)
    ).distinct()

    kpi_total = base_qs.count()
    kpi_pending = base_qs.filter(status='PENDING').count()
    kpi_approved = base_qs.filter(status__in=['APPROVED', 'COMPLETED']).count()
    kpi_rejected = base_qs.filter(status='REJECTED').count()
    count_returns = base_qs.filter(request_type='RETURN').count()
    count_cancels = base_qs.filter(request_type='CANCEL').count()

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'ALL').upper()
    type_filter = request.GET.get('type', 'ALL').upper()

    requests_qs = base_qs.select_related(
        'customer', 'order', 'order_item'
    ).prefetch_related('images')

    if search_query:
        requests_qs = requests_qs.filter(
            Q(request_number__icontains=search_query)
            | Q(order__order_number__icontains=search_query)
            | Q(customer__first_name__icontains=search_query)
            | Q(customer__last_name__icontains=search_query)
            | Q(reason__icontains=search_query)
        )
    if status_filter in dict(OrderRequest.STATUS_CHOICES):
        requests_qs = requests_qs.filter(status=status_filter)
    if type_filter in dict(OrderRequest.REQUEST_TYPE_CHOICES):
        requests_qs = requests_qs.filter(request_type=type_filter)

    p_data = _paginate_queryset(request, requests_qs, default_page_size=10)
    return render(request, "vendor/returns.html", {
        'vendor': vendor,
        'order_requests': p_data['page_items'],
        'page_obj': p_data['page_obj'],
        'paginator': p_data['paginator'],
        'querystring': p_data['querystring'],
        'elided_page_range': p_data['elided_page_range'],
        'page_size': p_data['page_size'],
        'total_count': p_data['total_count'],
        'search_query': search_query,
        'status_filter': status_filter,
        'type_filter': type_filter,
        'status_choices': OrderRequest.STATUS_CHOICES,
        'kpi_total': kpi_total,
        'kpi_pending': kpi_pending,
        'kpi_approved': kpi_approved,
        'kpi_rejected': kpi_rejected,
        'count_returns': count_returns,
        'count_cancels': count_cancels,
    })


def vendor_order_request_update(request, request_id):
    """Approve, reject, or complete a return/cancel request scoped to this vendor."""
    vendor = _get_dashboard_vendor(request)
    if not vendor:
        return redirect("login")

    if request.method != "POST":
        return redirect("vendor_returns")

    new_status = request.POST.get('status', '').upper()
    if new_status not in dict(OrderRequest.STATUS_CHOICES):
        messages.error(request, 'Select a valid request status.')
        return redirect("vendor_returns")

    with transaction.atomic():
        order_request = get_object_or_404(
            OrderRequest.objects.select_for_update().select_related('customer', 'order', 'order_item'),
            id=request_id,
        )
        belongs = (
            (order_request.order_item_id and order_request.order_item.vendor_id == vendor.id)
            or (order_request.order_item_id is None and order_request.order.items.filter(vendor=vendor).exists())
        )
        if not belongs:
            messages.error(request, 'Access denied. This request does not belong to your store.')
            return redirect("vendor_returns")

        order_request.status = new_status
        order_request.admin_notes = request.POST.get('admin_notes', '').strip()
        order_request.save(update_fields=['status', 'admin_notes', 'updated_at'])

        affected_items = (
            order_request.order.items.filter(pk=order_request.order_item_id, vendor=vendor)
            if order_request.order_item_id
            else order_request.order.items.filter(vendor=vendor)
        )

        if new_status in ['APPROVED', 'COMPLETED']:
            if order_request.request_type == 'CANCEL':
                for order_item in affected_items.select_related('product', 'variant', 'vendor'):
                    reference_id = f"CANCEL-{order_request.request_number}-{order_item.id}"
                    if order_item.product_id and not StockLog.objects.filter(reference_id=reference_id).exists():
                        inventory = order_item.variant if order_item.variant_id else order_item.product
                        previous_stock = inventory.stock_quantity
                        inventory.stock_quantity = previous_stock + order_item.quantity
                        update_fields = ['stock_quantity', 'updated_at']
                        if isinstance(inventory, Product):
                            update_fields.append('status')
                        inventory.save(update_fields=update_fields)
                        StockLog.objects.create(
                            product=order_item.product,
                            variant=order_item.variant,
                            vendor=order_item.vendor,
                            movement_type='RETURN',
                            quantity_changed=order_item.quantity,
                            previous_stock=previous_stock,
                            new_stock=inventory.stock_quantity,
                            reason='Stock restored after seller-approved cancellation',
                            reference_id=reference_id,
                        )
                    order_item.status = 'CANCELLED'
                    order_item.save(update_fields=['status', 'updated_at'])
                order_request.order.status = _sync_master_order_status(order_request.order, 'CANCELLED')
                order_request.order.save(update_fields=['status', 'updated_at'])
            else:
                affected_items.update(status='RETURNED')
                order_request.order.status = _sync_master_order_status(order_request.order, 'RETURNED')
                order_request.order.save(update_fields=['status', 'updated_at'])

            OrderStatusHistory.objects.create(
                order=order_request.order,
                order_item=order_request.order_item,
                vendor=vendor,
                old_status='CANCEL_REQUESTED' if order_request.request_type == 'CANCEL' else 'RETURN_REQUESTED',
                new_status=order_request.order.status,
                notes=f"Seller ({vendor.business_name}) {new_status.lower()} {order_request.get_request_type_display().lower()} request ({order_request.request_number}). {order_request.admin_notes}".strip(),
            )
        elif new_status == 'REJECTED':
            reverted_status = 'CONFIRMED' if order_request.request_type == 'CANCEL' else 'DELIVERED'
            for order_item in affected_items:
                order_item.status = reverted_status
                order_item.save(update_fields=['status', 'updated_at'])
            order_request.order.status = _sync_master_order_status(order_request.order, reverted_status)
            order_request.order.save(update_fields=['status', 'updated_at'])

            OrderStatusHistory.objects.create(
                order=order_request.order,
                order_item=order_request.order_item,
                vendor=vendor,
                old_status='CANCEL_REQUESTED' if order_request.request_type == 'CANCEL' else 'RETURN_REQUESTED',
                new_status=reverted_status,
                notes=f"Seller ({vendor.business_name}) rejected {order_request.get_request_type_display().lower()} request ({order_request.request_number}). {order_request.admin_notes}".strip(),
            )

        Notification.objects.create(
            user=order_request.customer,
            order=order_request.order,
            notification_type='CANCELLATION' if order_request.request_type == 'CANCEL' else 'RETURN',
            title=f'{order_request.get_request_type_display()} request {order_request.get_status_display().lower()}',
            message=f'Your request {order_request.request_number} was updated to {order_request.get_status_display()}. {order_request.admin_notes}'.strip(),
            data={
                'request_id': order_request.id,
                'request_number': order_request.request_number,
                'status': new_status,
            },
        )

    messages.success(request, f"Request {order_request.request_number} updated to {order_request.get_status_display()}.")
    return redirect("vendor_returns")
