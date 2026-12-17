from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from .models import Category, Product, CartItem, WishlistItem

from django.db.models import Q
from django.core.paginator import Paginator

from .forms import RegisterForm

from urllib.parse import quote
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

import base64
import logging
from . import ml_search



def home(request):
    categories = Category.objects.all()
    products = Product.objects.all().order_by('-created_at')[:9]
    context ={
        'categories': categories,
        'products': products
    }
    return render(request, 'shop/index.html', context)


def product_detail(request, id):
    product = Product.objects.filter(id = id).first()
    if product is None:
        return redirect('home')
    in_wishlist = (request.user.is_authenticated and WishlistItem.objects.filter(user=request.user, product=product).exists())


    context = {'product': product, 'in_wishlist':in_wishlist}
    return render(request, 'shop/product_detail.html', context)

# shopingg 
def _safe_next(request, default = "shopping"):
    nxt = request.POST.get('next', '')
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return reverse(default)

def _login_first(request):
    nxt = _safe_next(request, 'home')
    return redirect(f"{reverse('login')}?next={quote(nxt)}")

@login_required
def shopping(request):
    tab = request.GET.get('tab', 'cart')
    if tab not in ('cart', 'wishlist'):
        tab = 'cart'

    cart_items = list(
        CartItem.objects.filter(user=request.user).select_related('product', 'product__category') 
    )
    wishlist_items = list(
        WishlistItem.objects.filter(user=request.user).select_related('product', 'product__category') 
    )
    total = sum(item.subtotal for item in cart_items)
    
    return render(request, 'shop/shopping.html', {'active_tab': tab,
                                                'cart_items':cart_items,
                                                  'wishlist_items':wishlist_items,
                                                    'total':total  })

def add_to_cart(request, id):
    if request.method != 'POST':
        return redirect('home')
    if not request.user.is_authenticated:
        return _login_first(request)
    product = Product.objects.filter(id = id).first()
    if product is None:
        return redirect('home')

    try:
        quantity = int(request.POST.get('quantity', 1))
    except ValueError:
        quantity = 1
    quantity = max(1, min(quantity, 99))
    item, created = CartItem.objects.get_or_create(
        user = request.user, product=product,defaults={'quantity': quantity}
    )
    if not created:
        item.quantity = min(item.quantity + quantity, 99)
        item.save()
    messages.success(request, f'{product.name} сагсанд нэмэгдлээ')
    return redirect(_safe_next(request))

def update_cart_item(request, item_id):
    if request.method != 'POST' or not request.user.is_authenticated:
        return redirect('home')
    item = CartItem.objects.filter(id=item_id, user=request.user).first()
    if item:
        if request.POST.get('action') == 'inc':
            item.quantity = min(item.quantity+1, 99)
        else:
            item.quantity = max(item.quantity-1, 1)
        item.save()
    return redirect(_safe_next(request))

def remove_cart_item(request, item_id):
    if request.method != 'POST' or not request.user.is_authenticated:
        return redirect('home')

    CartItem.objects.filter(id=item_id, user=request.user).delete()
    return redirect(_safe_next(request))


def toggle_wishlist(request, id):
    if request.method != 'POST':
        return redirect('home')
    if not request.user.is_authenticated:
        return _login_first(request)

    product = Product.objects.filter(id=id).first()
    if product is None:
        return redirect('home')

    item = WishlistItem.objects.filter(user=request.user, product=product).first()
    if item:
        item.delete()
        messages.success(request, f'«{product.name}» дуртай бараанаас хасагдлаа.')
    else:
        WishlistItem.objects.create(user=request.user, product=product)
        messages.success(request, f'«{product.name}» дуртай бараанд нэмэгдлээ.')
    return redirect(_safe_next(request))

# duussan


def search_result(request):
    query = request.GET.get('q', '')

    products = Product.objects.filter(
        Q(name__icontains = query)|
        Q(description__icontains = query)|
        Q(category__name__icontains=query)
    ).distinct()

    paginator = Paginator(products, 8)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'query': query,
        'products': page_obj,
        'page_obj':page_obj
    }
    return render(request, 'shop/search_results.html', context)

def about(request):
    return render(request, 'shop/about.html')
def register(request):
    if request.user.is_authenticated:
        return redirect('account')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Амжилттай бүртгүүллээ!')
            return redirect('account')
    else:
        form = RegisterForm()
    return render(request, 'shop/register.html', {'form': form})


@login_required
def account(request):
    return render(request, 'shop/account.html', {'profile_user': request.user})

def category_detail(request, id):
    category = Category.objects.filter(id=id).first()
    if category is None:
        return redirect('home')
    products = category.products.all().order_by('-created_at')
    
    context = {
        'category': category,
        'categories': Category.objects.all(),
        'products': products
    }
    return render(request, 'shop/category.html', context)








def image_search(request):
    if request.method != 'POST' or 'image' not in request.FILES:
        return redirect('home')

    upload = request.FILES['image']
    if upload.size > 5 * 1024 * 1024 or not upload.content_type.startswith('image/'):
        messages.error(request, 'Зөвхөн 5MB-аас бага зураг оруулна уу.')
        return redirect('home')

    data = upload.read()
    try:
        predictions, top_score, query_vector = ml_search.search(data)
    except ImportError:
        messages.error(request, 'Зургаар хайх сангууд (torch, open_clip, faiss) суугаагүй байна.')
        return redirect('home')
    except Exception:
        logging.exception('image search failed')       # терминалд бүтэн алдаа гарна
        messages.error(request, 'Зургийг боловсруулж чадсангүй. Өөр зураг оруулж үзнэ үү.')
        return redirect('home')

    top_score = round(top_score, 3)
    print(f"[image-search] top_score={top_score} top={predictions[0]['name']} {predictions[0]['percent']}%")

    not_found = top_score < ml_search.MIN_SIMILARITY
    products = [] if not_found else ml_search.similar_products(predictions, query_vector)
    for p in products:
        print(f"    {p.similarity:.3f}  {p.part_type}  {p.name}")

    return render(request, 'shop/image_results.html', {
        'preview': base64.b64encode(data).decode(),
        'content_type': upload.content_type,
        'predictions': predictions,
        'products': products,
        'not_found': not_found,
        'top_label': predictions[0]['label'],
    })