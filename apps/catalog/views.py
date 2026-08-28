from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Category, Product, Wishlist, Review
from .forms import ReviewForm


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(name__icontains=query)

    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()

    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except ValueError:
            min_price = ''

    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except ValueError:
            max_price = ''

    sort_by = request.GET.get('sort', 'newest')
    sort_mapping = {
        'newest': '-created',
        'price_asc': 'price',
        'price_desc': '-price',
        'name': 'name',
    }
    order_field = sort_mapping.get(sort_by, '-created')
    products = products.order_by(order_field)

    paginator = Paginator(products, 6)
    page = request.GET.get('page')

    try:
        products_page = paginator.page(page)
    except PageNotAnInteger:
        products_page = paginator.page(1)
    except EmptyPage:
        products_page = paginator.page(paginator.num_pages)

    user_wishlist_ids = []
    if request.user.is_authenticated:
        user_wishlist_ids = list(request.user.wishlist_items.values_list('product_id', flat=True))

    context = {
        'category': category,
        'categories': categories,
        'products': products_page,
        'query': query,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by,
        'user_wishlist_ids': user_wishlist_ids,
    }
    return render(request, 'catalog/product_list.html', context)


def product_detail(request, id, slug):
    product = get_object_or_404(Product, id=id, slug=slug, available=True)
    reviews = product.reviews.select_related('user')
    user_has_reviewed = False
    is_favorite = False

    if request.user.is_authenticated:
        user_has_reviewed = reviews.filter(user=request.user).exists()
        is_favorite = Wishlist.objects.filter(user=request.user, product=product).exists()

    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('accounts:login')

        if user_has_reviewed:
            messages.warning(request, 'Вы уже оставили отзыв на этот товар.')
            return redirect(product.get_absolute_url())

        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            review.save()
            messages.success(request, 'Спасибо! Ваш отзыв успешно опубликован.')
            return redirect(product.get_absolute_url())
    else:
        form = ReviewForm()

    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'reviews': reviews,
        'form': form,
        'user_has_reviewed': user_has_reviewed,
        'is_favorite': is_favorite,
    })


@require_POST
def wishlist_toggle(request, product_id):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized', 'message': 'Требуется авторизация'}, status=401)

    product = get_object_or_404(Product, id=product_id)
    wishlist_item, created = Wishlist.objects.get_or_create(user=request.user, product=product)

    if not created:
        wishlist_item.delete()
        is_favorite = False
    else:
        is_favorite = True

    total_count = request.user.wishlist_items.count()
    return JsonResponse({
        'status': 'ok',
        'is_favorite': is_favorite,
        'total_count': total_count
    })


@login_required
def wishlist_list(request):
    wishlist_items = request.user.wishlist_items.select_related('product__category')
    return render(request, 'catalog/wishlist.html', {'wishlist_items': wishlist_items})