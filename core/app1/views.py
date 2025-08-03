from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.utils import timezone
from django.db.models import Sum, Count
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek
from django.http import JsonResponse, HttpResponse
from django.template.loader import get_template
from django.contrib.auth import get_user_model
from xhtml2pdf import pisa
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Product, StockHistory, Sale, SaleItem, Supplier, CustomUser, Category, Customer, Payment
from .forms import ProductForm, StockTransactionForm, SaleItemFormSet, LoginForm, CategoryForm, CustomerForm, PaymentForm, CreditSaleForm
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from .forms import LoginForm
from django.contrib.auth.forms import UserCreationForm
from django.views.decorators.csrf import csrf_exempt
from .forms import ReturnForm
from decimal import Decimal
from django.db import models

# ✅ Role Checkers
def is_admin(user):
    return user.is_authenticated and user.role == 'admin'

def is_cashier(user):
    print("Checking user:", user, "role:", getattr(user, 'role', None))
    return user.is_authenticated and user.role == 'cashier'


# ✅ Product CRUD — Admin only
@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def product_list(request):
    suppliers = Supplier.objects.all()

    products = Product.objects.all()
    categories = Category.objects.all()
    return render(request, 'app1/product_list.html', {'products': products, 'categories': categories, 'suppliers': suppliers})

@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def product_create(request):
    form = ProductForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('product_list')
    return render(request, 'app1/product_form.html', {'form': form, 'title': 'Add Product'})

@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if form.is_valid():
        form.save()
        return redirect('product_list')
    return render(request, 'app1/product_form.html', {'form': form, 'title': 'Edit Product'})

@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        return redirect('product_list')
    return render(request, 'app1/product_confirm_delete.html', {'product': product})


# ✅ Stock Transaction — Admin only
@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def stock_transaction_view(request):
    form = StockTransactionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        sku = form.cleaned_data['sku']
        quantity = form.cleaned_data['quantity']
        reason = form.cleaned_data['reason']
        try:
            product = Product.objects.get(sku=sku)
        except Product.DoesNotExist:
            messages.error(request, "Product not found!")
            return redirect('stock_transaction')
        
        product.quantity += quantity
        product.save()

        StockHistory.objects.create(
            product=product,
            change=quantity,
            reason=reason,
            user=request.user
        )

        messages.success(request, f"{quantity} units {'added' if quantity > 0 else 'removed'} from {product.name}")
        return redirect('stock_transaction')

    return render(request, 'app1/stock_transaction.html', {'form': form})


@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
@transaction.atomic
def create_sale(request):
    payment_choices = Sale.PAYMENT_METHOD_CHOICES
    customers = Customer.objects.all().order_by('name')
    
    # Get customer from URL parameter
    customer_id = request.GET.get('customer')
    selected_customer = None
    
    if customer_id:
        try:
            selected_customer = Customer.objects.get(id=customer_id)
        except Customer.DoesNotExist:
            pass
    
    if request.method == 'POST':
        formset = SaleItemFormSet(request.POST)
        payment_method = request.POST.get('payment_method', 'cash')
        customer_id = request.POST.get('customer')
        paid_amount = Decimal(request.POST.get('paid_amount', 0))
        
        # If cashier, force sale_discount to 0
        if request.user.role == 'cashier':
            sale_discount = 0
        else:
            sale_discount = request.POST.get('sale_discount', 0)
            
        if formset.is_valid():
            if not CustomUser.objects.filter(id=request.user.id).exists():
                messages.error(request, "Cashier user does not exist. Please log in again.")
                return redirect('login')
                
            # Get customer if selected
            customer = None
            if customer_id:
                try:
                    customer = Customer.objects.get(id=customer_id)
                except Customer.DoesNotExist:
                    pass
                    
            sale = Sale.objects.create(
                total_amount=0,
                cashier=request.user,
                customer=customer,
                payment_method=payment_method,
                paid_amount=paid_amount,
                discount=sale_discount or 0
            )
            total = 0
            created_items = 0
            for form in formset:
                if not form.cleaned_data:
                    continue
                product = form.cleaned_data.get('product')
                quantity = form.cleaned_data.get('quantity')
                price = form.cleaned_data.get('price_per_item')
                # If cashier, force item_discount to 0
                if request.user.role == 'cashier':
                    item_discount = 0
                else:
                    item_discount = form.cleaned_data.get('discount') or 0
                if product and quantity and price:
                    try:
                        product = Product.objects.get(id=product.id)
                    except Product.DoesNotExist:
                        messages.error(request, "Product not found. Sale not completed.")
                        sale.delete()
                        return redirect('create_sale')
                    SaleItem.objects.create(
                        sale=sale,
                        product=product,
                        quantity=quantity,
                        price_per_item=price,
                        discount=item_discount
                    )
                    product.quantity -= quantity
                    product.save()
                    
                    # Create stock history log for the sale
                    StockHistory.objects.create(
                        product=product,
                        change=-quantity,  # Negative because stock is being reduced
                        reason=f"Sale #{sale.id} - {quantity} units sold",
                        user=request.user
                    )
                    
                    total += (price * quantity) - item_discount
                    created_items += 1
            if created_items == 0:
                sale.delete()
                messages.error(request, "No valid items in sale. Sale not completed.")
                return redirect('create_sale')
            total -= Decimal(sale_discount or 0)
            sale.total_amount = total
            sale.save()
            
            # Update customer balance if credit sale
            if payment_method == 'credit' and customer:
                customer.current_balance += sale.remaining_amount
                customer.save()
                
            return render(request, 'app1/sale_success.html', {'sale': sale})
    else:
        formset = SaleItemFormSet()
    return render(request, 'app1/sale_create.html', {
        'formset': formset, 
        'payment_choices': payment_choices,
        'customers': customers,
        'selected_customer': selected_customer
    })

    
@csrf_exempt
@login_required


@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def sale_success(request):
    return render(request, 'app1/sale_success.html')


# ✅ Sales Listing — Admin + Cashier
@login_required
def sales_list(request):
    sales = Sale.objects.prefetch_related('items__product').order_by('-date')
    return render(request, 'app1/sales_list.html', {'sales': sales})


# ✅ Dashboard — Admin Only
@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def dashboard(request):
    total_products = Product.objects.count()
    low_stock_products = Product.objects.filter(quantity__lt=10)

    today = timezone.now().date()
    today_sales = Sale.objects.filter(date__date=today)
    total_sales_today = today_sales.aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Get sales from last 24 hours
    from datetime import timedelta
    last_24_hours = timezone.now() - timedelta(hours=24)
    recent_sales_24h = Sale.objects.select_related('cashier').filter(date__gte=last_24_hours).order_by('-date')[:10]
    total_sales_24h = Sale.objects.filter(date__gte=last_24_hours).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Keep the original recent_sales for backward compatibility
    recent_sales = Sale.objects.select_related('cashier').order_by('-date')[:5]
    from app1.models import SaleItem
    top_selling = (
        SaleItem.objects
        .values('product__name')
        .annotate(total_sold=Sum('quantity'))
        .order_by('-total_sold')[:5]
    )
    return render(request, 'app1/dashboard.html', {
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'total_sales_today': total_sales_today,
        'total_sales_24h': total_sales_24h,
        'recent_sales': recent_sales,
        'recent_sales_24h': recent_sales_24h,
        'top_selling': top_selling,
    })


# ✅ Stock History — Admin only
@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def stock_logs(request):
    logs = StockHistory.objects.select_related('product', 'user').order_by('-created_at')
    products = Product.objects.all()
    users = CustomUser.objects.all()
    # Filtering
    product_id = request.GET.get('product')
    user_id = request.GET.get('user')
    date = request.GET.get('date')
    if product_id:
        logs = logs.filter(product_id=product_id)
    if user_id:
        logs = logs.filter(user_id=user_id)
    if date:
        logs = logs.filter(created_at__date=date)
    
    # Calculate statistics
    total_logs = logs.count()
    stock_added = logs.filter(change__gt=0).count()
    stock_reduced = logs.filter(change__lt=0).count()
    
    return render(request, 'app1/stock_logs.html', {
        'logs': logs, 
        'products': products, 
        'users': users,
        'total_logs': total_logs,
        'stock_added': stock_added,
        'stock_reduced': stock_reduced
    })


# ✅ Restock — Admin only
@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def restock_request(request):
    suppliers = Supplier.objects.prefetch_related('product_set')
    return render(request, 'app1/restock.html', {'suppliers': suppliers})


# ✅ Sales Report — Admin only
@login_required
@user_passes_test(is_admin)
def sales_report(request):
    # Get search parameters
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    payment_method = request.GET.get('payment_method', '')
    min_amount = request.GET.get('min_amount', '')
    max_amount = request.GET.get('max_amount', '')
    
    # Base queryset
    sales_queryset = Sale.objects.select_related('customer', 'cashier').prefetch_related('items__product')
    
    # Apply filters
    if search_query:
        sales_queryset = sales_queryset.filter(
            models.Q(id__icontains=search_query) |
            models.Q(customer__name__icontains=search_query) |
            models.Q(cashier__username__icontains=search_query) |
            models.Q(items__product__name__icontains=search_query)
        ).distinct()
    
    if date_from:
        sales_queryset = sales_queryset.filter(date__date__gte=date_from)
    
    if date_to:
        sales_queryset = sales_queryset.filter(date__date__lte=date_to)
    
    if payment_method:
        sales_queryset = sales_queryset.filter(payment_method=payment_method)
    
    if min_amount:
        sales_queryset = sales_queryset.filter(total_amount__gte=min_amount)
    
    if max_amount:
        sales_queryset = sales_queryset.filter(total_amount__lte=max_amount)
    
    # Get filtered sales
    sales = sales_queryset.order_by('-date')
    
    # Calculate summary statistics
    total_sales = sales.count()
    total_revenue = sales.aggregate(total=Sum('total_amount'))['total'] or 0
    total_discount = sales.aggregate(total=Sum('discount'))['total'] or 0
    total_refunds = sales.aggregate(total=Sum('return__amount'))['total'] or 0
    net_revenue = total_revenue - total_discount - total_refunds
    
    # Daily sales (filtered)
    daily = sales.annotate(day=TruncDay('date')).values('day').annotate(
        total=Sum('total_amount'),
        count=Count('id')
    ).order_by('-day')
    
    # Monthly sales (filtered)
    monthly = sales.annotate(month=TruncMonth('date')).values('month').annotate(
        total=Sum('total_amount'),
        count=Count('id')
    ).order_by('-month')
    
    # Payment method totals (filtered)
    payment_totals = {}
    for method, _ in Sale.PAYMENT_METHOD_CHOICES:
        total = sales.filter(payment_method=method).aggregate(total=Sum('total_amount'))['total'] or 0
        payment_totals[method] = total
    
    # Calculate refunds per sale
    from app1.models import Return
    refunds = {}
    for sale in sales:
        refunds[sale.id] = Return.objects.filter(sale=sale).aggregate(total=Sum('amount'))['total'] or 0
    
    # Profit/Loss calculations (filtered)
    def calculate_profit_loss(items_queryset):
        revenue = sum(i.price_per_item * i.quantity for i in items_queryset)
        cost = sum((i.product.cost_price if i.product else 0) * i.quantity for i in items_queryset)
        profit = revenue - cost
        return revenue, cost, profit
    
    # Profit/Loss by day
    profit_loss_day = []
    for d in daily:
        day = d['day']
        items = SaleItem.objects.filter(sale__in=sales.filter(date__date=day.date()))
        revenue, cost, profit = calculate_profit_loss(items)
        profit_loss_day.append({
            'period': day, 
            'revenue': revenue, 
            'cost': cost, 
            'profit': profit,
            'sales_count': d['count']
        })
    
    # Profit/Loss by week
    profit_loss_week = []
    for w in sales.annotate(week=TruncWeek('date')).values('week').distinct().order_by('-week'):
        week = w['week']
        items = SaleItem.objects.filter(sale__in=sales.filter(
            date__week=week.isocalendar()[1], 
            date__year=week.year
        ))
        revenue, cost, profit = calculate_profit_loss(items)
        profit_loss_week.append({
            'period': week, 
            'revenue': revenue, 
            'cost': cost, 
            'profit': profit
        })
    
    # Profit/Loss by month
    profit_loss_month = []
    for m in monthly:
        month = m['month']
        items = SaleItem.objects.filter(sale__in=sales.filter(
            date__month=month.month, 
            date__year=month.year
        ))
        revenue, cost, profit = calculate_profit_loss(items)
        margin_percentage = (profit / revenue * 100) if revenue > 0 else 0
        profit_loss_month.append({
            'period': month, 
            'revenue': revenue, 
            'cost': cost, 
            'profit': profit,
            'sales_count': m['count'],
            'margin_percentage': margin_percentage
        })
    
    # Top selling products
    top_products = SaleItem.objects.filter(sale__in=sales).values(
        'product__name'
    ).annotate(
        total_quantity=Sum('quantity'),
        total_revenue=Sum(models.F('price_per_item') * models.F('quantity'))
    ).order_by('-total_quantity')[:10]
    
    # Top customers
    top_customers = sales.values('customer__name').annotate(
        total_spent=Sum('total_amount'),
        visit_count=Count('id')
    ).filter(customer__isnull=False).order_by('-total_spent')[:10]
    
    # Average order value
    avg_order_value = total_revenue / total_sales if total_sales > 0 else 0
    
    # Sales by hour (for daily patterns)
    sales_by_hour = sales.extra(
        select={'hour': "EXTRACT(hour FROM date)"}
    ).values('hour').annotate(
        count=Count('id'),
        total=Sum('total_amount')
    ).order_by('hour')
    
    context = {
        'sales': sales,
        'daily': daily,
        'monthly': monthly,
        'payment_totals': payment_totals,
        'refunds': refunds,
        'profit_loss_day': profit_loss_day,
        'profit_loss_week': profit_loss_week,
        'profit_loss_month': profit_loss_month,
        'top_products': top_products,
        'top_customers': top_customers,
        'sales_by_hour': sales_by_hour,
        'summary': {
            'total_sales': total_sales,
            'total_revenue': total_revenue,
            'total_discount': total_discount,
            'total_refunds': total_refunds,
            'net_revenue': net_revenue,
            'avg_order_value': avg_order_value,
        },
        'filters': {
            'search_query': search_query,
            'date_from': date_from,
            'date_to': date_to,
            'payment_method': payment_method,
            'min_amount': min_amount,
            'max_amount': max_amount,
        },
        'payment_methods': Sale.PAYMENT_METHOD_CHOICES,
    }
    
    return render(request, 'app1/sales_report.html', context)


# ✅ Sale Invoice + PDF
@login_required
def sale_invoice(request, sale_id):
    sale = get_object_or_404(Sale.objects.select_related('customer', 'cashier'), id=sale_id)
    sale_items = sale.items.select_related('product')
    total = sum(item.quantity * item.price_per_item - item.discount for item in sale_items) - sale.discount
    returns = sale.return_set.select_related('sale_item')
    return render(request, 'app1/invoice.html', {
        'sale': sale,
        'sale_items': sale_items,
        'total': total,
        'returns': returns,
    })



@login_required
def sale_invoice_pdf(request, sale_id):
    sale = get_object_or_404(Sale.objects.select_related('customer', 'cashier'), id=sale_id)
    sale_items = sale.items.select_related('product')
    total = sum(item.quantity * item.price_per_item - item.discount for item in sale_items) - sale.discount
    returns = sale.return_set.select_related('sale_item')
    template_path = 'app1/invoice_pdf.html'
    context = {
        'sale': sale,
        'sale_items': sale_items,
        'total': total,
        'returns': returns,
    }
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'filename="invoice_{sale.id}.pdf"'
    template = get_template(template_path)
    html = template.render(context)
    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('❌ Error generating PDF')
    return response

# ✅ Barcode Lookup APIs
def product_lookup(request):
    barcode = request.GET.get('barcode')
    try:
        product = Product.objects.get(sku=barcode)
        return JsonResponse({
            "success": True,
            "product": {
                "id": product.id,
                "name": product.name,
                "price": float(product.selling_price),
                "stock": product.quantity,
            }
        })
    except Product.DoesNotExist:
        return JsonResponse({"success": False})

def get_product_by_barcode(request):
    barcode = request.GET.get('barcode')
    try:
        product = Product.objects.get(barcode=barcode)
        return JsonResponse({
            'success': True,
            'name': product.name,
            'sku': product.sku,
            'price': product.selling_price,
            'quantity': product.quantity
        })
    except Product.DoesNotExist:
        return JsonResponse({'success': False})

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request=request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if hasattr(user, 'role'):
                if user.role == 'admin':
                    return redirect('dashboard')
                elif user.role == 'cashier':
                    return redirect('create_sale')
                else:
                    return redirect('dashboard')
            else:
                return redirect('dashboard')
    else:
        form = LoginForm()  # ✅ yeh block GET request ke liye hamesha chalega

    return render(request, 'app1/login.html', {'form': form})  # ✅ yahan pe 'form' hamesha defined hoga




def logout_view(request):
    logout(request)
    return redirect('login')




User = get_user_model()

def user_list(request):
    users = User.objects.all()
    return render(request, 'app1/user_list.html', {'users': users})




from .forms import CustomUserCreationForm


@login_required
@user_passes_test(is_admin)
def user_create(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'User created successfully!')
        return redirect('user_list')
    else:
        form = CustomUserCreationForm()
    return render(request, 'app1/user_form.html', {'form': form})

@login_required
@user_passes_test(is_admin)
def user_edit(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id)
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'User updated successfully!')
            return redirect('user_list')
    else:
        form = CustomUserCreationForm(instance=user)
    return render(request, 'app1/user_form.html', {'form': form, 'edit': True, 'user_obj': user})

@login_required
@user_passes_test(is_admin)
def user_delete(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id)
    if request.method == 'POST':
        user.delete()
        messages.success(request, 'User deleted successfully!')
        return redirect('user_list')
    return render(request, 'app1/user_confirm_delete.html', {'user_obj': user})


@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def return_view(request, sale_id):
    sale = get_object_or_404(Sale, id=sale_id)
    if request.method == 'POST':
        form = ReturnForm(request.POST, sale=sale)
        if form.is_valid():
            ret = form.save(commit=False)
            ret.sale = sale
            ret.save()
            # Update product stock
            if ret.sale_item and ret.quantity:
                product = ret.sale_item.product
                product.quantity += ret.quantity
                product.save()
                
                # Create stock history log for the return
                StockHistory.objects.create(
                    product=product,
                    change=ret.quantity,  # Positive because stock is being added back
                    reason=f"Return from Sale #{sale.id} - {ret.quantity} units returned",
                    user=request.user
                )
            messages.success(request, 'Return processed successfully!')
            return redirect('sale_invoice', sale_id=sale.id)
    else:
        form = ReturnForm(sale=sale)
    return render(request, 'app1/return_form.html', {'form': form, 'sale': sale})


@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category added successfully!')
            return redirect('product_list')
    else:
        form = CategoryForm()
    return render(request, 'app1/category_form.html', {'form': form})

@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def category_edit(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully!')
            return redirect('product_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'app1/category_form.html', {'form': form, 'edit': True, 'category_obj': category})

@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def category_delete(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted successfully!')
        return redirect('product_list')
    return render(request, 'app1/category_confirm_delete.html', {'category_obj': category})





from .models import Supplier
from .forms import SupplierForm
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import user_passes_test

def is_admin(user):
    return user.is_authenticated and user.role == 'admin'

@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def supplier_list(request):
    suppliers = Supplier.objects.all()
    return render(request, 'app1/supplier_list.html', {'suppliers': suppliers})

@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def supplier_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    return render(request, 'app1/supplier_form.html', {'form': form})

@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            return redirect('supplier_list')
    else:
        form = SupplierForm(instance=supplier)
    return render(request, 'app1/supplier_form.html', {'form': form})

@user_passes_test(lambda u: u.is_authenticated and (u.role == 'cashier' or u.role == 'admin'))
def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        supplier.delete()
        return redirect('supplier_list')
    return render(request, 'app1/supplier_confirm_delete.html', {'supplier': supplier})

@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def sale_receipt(request, sale_id):
    sale = get_object_or_404(Sale.objects.select_related('customer', 'cashier'), id=sale_id)
    sale_items = sale.items.all()
    total = sum(item.subtotal() for item in sale_items) - sale.discount
    return render(request, 'app1/receipt.html', {'sale': sale, 'store_name': 'Store Name'})


# Customer Management Views
@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def customer_list(request):
    # Get search and filter parameters
    search_query = request.GET.get('search', '')
    balance_filter = request.GET.get('balance_filter', '')
    credit_filter = request.GET.get('credit_filter', '')
    sort_by = request.GET.get('sort_by', '-created_at')
    
    # Base queryset
    customers = Customer.objects.all()
    
    # Apply search filter
    if search_query:
        customers = customers.filter(
            models.Q(name__icontains=search_query) |
            models.Q(contact__icontains=search_query) |
            models.Q(address__icontains=search_query)
        )
    
    # Apply balance filter
    if balance_filter == 'has_balance':
        customers = customers.filter(current_balance__gt=0)
    elif balance_filter == 'paid_up':
        customers = customers.filter(current_balance=0)
    
    # Apply credit filter
    if credit_filter == 'has_credit':
        customers = customers.filter(credit_limit__gt=0)
    elif credit_filter == 'no_credit':
        customers = customers.filter(credit_limit=0)
    
    # Apply sorting
    if sort_by == 'name':
        customers = customers.order_by('name')
    elif sort_by == 'balance':
        customers = customers.order_by('-current_balance')
    elif sort_by == 'credit_limit':
        customers = customers.order_by('-credit_limit')
    elif sort_by == 'recent':
        customers = customers.order_by('-created_at')
    else:
        customers = customers.order_by('-created_at')
    
    # Calculate summary statistics
    total_customers = customers.count()
    customers_with_balance = customers.filter(current_balance__gt=0).count()
    total_outstanding = customers.aggregate(total=Sum('current_balance'))['total'] or 0
    total_credit_limit = customers.aggregate(total=Sum('credit_limit'))['total'] or 0
    available_credit = total_credit_limit - total_outstanding
    
    # Get top customers by balance and credit usage
    top_balance_customers = customers.filter(current_balance__gt=0).order_by('-current_balance')[:5]
    top_credit_customers = customers.filter(credit_limit__gt=0).order_by('-credit_limit')[:5]
    
    # Get recent customers
    recent_customers = customers.order_by('-created_at')[:5]
    
    # Get customer activity (sales and payments in last 30 days)
    from django.utils import timezone
    from datetime import timedelta
    
    thirty_days_ago = timezone.now() - timedelta(days=30)
    active_customers = customers.filter(
        models.Q(sale__date__gte=thirty_days_ago) |
        models.Q(payment__created_at__gte=thirty_days_ago)
    ).distinct().count()
    
    context = {
        'customers': customers,
        'summary': {
            'total_customers': total_customers,
            'customers_with_balance': customers_with_balance,
            'total_outstanding': total_outstanding,
            'total_credit_limit': total_credit_limit,
            'available_credit': available_credit,
            'active_customers': active_customers,
        },
        'top_balance_customers': top_balance_customers,
        'top_credit_customers': top_credit_customers,
        'recent_customers': recent_customers,
        'filters': {
            'search_query': search_query,
            'balance_filter': balance_filter,
            'credit_filter': credit_filter,
            'sort_by': sort_by,
        },
    }
    
    return render(request, 'app1/customer_list.html', context)


@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def customer_create(request):
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer created successfully!')
            return redirect('customer_list')
    else:
        form = CustomerForm()
    return render(request, 'app1/customer_form.html', {'form': form, 'title': 'Add Customer'})


@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def customer_edit(request, customer_id):
    customer = get_object_or_404(Customer, id=customer_id)
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer updated successfully!')
            return redirect('customer_list')
    else:
        form = CustomerForm(instance=customer)
    return render(request, 'app1/customer_form.html', {'form': form, 'title': 'Edit Customer'})


@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def customer_delete(request, customer_id):
    customer = get_object_or_404(Customer, id=customer_id)
    if request.method == 'POST':
        customer.delete()
        messages.success(request, 'Customer deleted successfully!')
        return redirect('customer_list')
    return render(request, 'app1/customer_confirm_delete.html', {'customer': customer})


# Payment Views
@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def payment_create(request):
    # Get customer from URL parameter
    customer_id = request.GET.get('customer')
    initial_data = {}
    
    if customer_id:
        try:
            customer = Customer.objects.get(id=customer_id)
            initial_data['customer'] = customer
        except Customer.DoesNotExist:
            pass
    
    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.created_by = request.user
            payment.save()
            messages.success(request, f'Payment of Rs. {payment.amount} recorded successfully!')
            return redirect('customer_list')
    else:
        form = PaymentForm(initial=initial_data)
    
    return render(request, 'app1/payment_form.html', {'form': form})


@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.role == 'admin' or u.role == 'cashier'))
def customer_detail(request, customer_id):
    customer = get_object_or_404(Customer, id=customer_id)
    sales = Sale.objects.filter(customer=customer).order_by('-date')
    payments = Payment.objects.filter(customer=customer).order_by('-created_at')
    
    context = {
        'customer': customer,
        'sales': sales,
        'payments': payments,
    }
    return render(request, 'app1/customer_detail.html', context)