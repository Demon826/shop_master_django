from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import CustomUserCreationForm, UserProfileForm


def register(request):
    if request.user.is_authenticated:
        return redirect('catalog:product_list')
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно!')
            return redirect('catalog:product_list')
    else:
        form = CustomUserCreationForm()
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile(request):
    user = request.user

    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Данные профиля успешно обновлены!')
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=user)

    # Предзагружаем заказы вместе с вложенными товарами для быстрого отображения
    orders = user.orders.prefetch_related('items__product').order_by('-created')
    wishlist_count = user.wishlist_items.count()

    context = {
        'form': form,
        'orders': orders,
        'wishlist_count': wishlist_count,
    }
    return render(request, 'accounts/profile.html', context)