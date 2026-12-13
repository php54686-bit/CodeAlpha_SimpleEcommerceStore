import json
from decimal import Decimal

from django.shortcuts import render
from django.db import transaction

from .models import Product, Order, OrderItem


def home(request):
    products = Product.objects.all()
    return render(request, 'store/home.html', {
        'products': products
    })


def cart(request):
    return render(request, 'store/cart.html')
def product_detail(request, product_id):
    product = Product.objects.get(id=product_id)

    return render(
        request,
        'store/product_detail.html',
        {'product': product}
    )


def checkout(request):

    if request.method == 'POST':
        try:
            customer_name = request.POST.get('name', '').strip()
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            address = request.POST.get('address', '').strip()

            cart_data = json.loads(
                request.POST.get('cart_data', '[]')
            )

            if not all([customer_name, email, phone, address]):
                raise ValueError("Please fill in all customer details.")

            if not isinstance(cart_data, list) or not cart_data:
                raise ValueError("Your cart is empty.")

            quantities = {}

            for item in cart_data:
                product_id = int(item['id'])
                quantity = int(item['quantity'])

                if quantity <= 0:
                    raise ValueError("Invalid quantity.")

                quantities[product_id] = (
                    quantities.get(product_id, 0) + quantity
                )

            with transaction.atomic():

                products = Product.objects.select_for_update().filter(
                    id__in=quantities.keys()
                )

                if products.count() != len(quantities):
                    raise ValueError("Product is unavailable.")

                total = Decimal('0.00')

                for product in products:
                    quantity = quantities[product.id]

                    if product.stock < quantity:
                        raise ValueError(
                            f"Not enough stock for {product.name}."
                        )

                    total += product.price * quantity

                order = Order.objects.create(
                    user=request.user if
                request.user.is_authenticated else None,
                    customer_name=customer_name,
                    email=email,
                    phone=phone,
                    address=address,
                    total_amount=total
                )

                for product in products:
                    quantity = quantities[product.id]

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=quantity,
                        price=product.price
                    )

                    product.stock -= quantity
                    product.save(update_fields=['stock'])

            return render(
                request,
                'store/order_success.html',
                {'order': order}
            )

        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as error:

            return render(
                request,
                'store/checkout.html',
                {'error': str(error)}
            )

    return render(request, 'store/checkout.html')
from django.contrib.auth.models import User
from django.shortcuts import render, redirect


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if password != confirm_password:
            return render(request, 'store/register.html', {
                'error': 'Passwords do not match!'
            })

        if User.objects.filter(username=username).exists():
            return render(request, 'store/register.html', {
                'error': 'Username already exists!'
            })

        if User.objects.filter(email=email).exists():
            return render(request, 'store/register.html', {
                'error': 'Email already registered!'
            })

        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        return redirect('login')

    return render(request, 'store/register.html')
from django.contrib.auth import authenticate, login, logout
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('home')

        return render(request, 'store/login.html', {
            'error': 'Invalid username or password!'
        })

    return render(request, 'store/login.html')

def user_logout(request):
    logout(request)
    return redirect('home')
from django.contrib.auth.decorators import login_required


@login_required(login_url='login')
def order_history(request):
    orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(
        request,
        'store/order_history.html',
        {'orders': orders}
    )
@login_required(login_url='login')
def profile(request):
    return render(
        request,
        'store/profile.html'
    )
@login_required(login_url='login')
def edit_profile(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()

        if not username or not email:
            return render(request, 'store/edit_profile.html', {
                'error': 'Username and email are required.'
            })

        if User.objects.filter(username=username).exclude(pk=request.user.pk).exists():
            return render(request, 'store/edit_profile.html', {
                'error': 'That username is already taken.'
            })

        if User.objects.filter(email=email).exclude(pk=request.user.pk).exists():
            return render(request, 'store/edit_profile.html', {
                'error': 'That email is already registered.'
            })

        request.user.username = username
        request.user.email = email
        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.save()

        return redirect('profile')

    return render(request, 'store/edit_profile.html')