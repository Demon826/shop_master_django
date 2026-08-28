document.addEventListener('DOMContentLoaded', () => {
    // 1. Асинхронное добавление в корзину
    const cartForms = document.querySelectorAll('form[action*="/cart/add/"]');
    const cartBadges = [
        document.querySelector('#cart-count-badge'),
        document.querySelector('#cart-count-badge-mob')
    ].filter(Boolean);

    cartForms.forEach(form => {
        form.addEventListener('submit', async (e) => {
            if (!form.querySelector('input[name="override"]')) {
                e.preventDefault();

                const submitBtn = form.querySelector('button[type="submit"]');
                const originalHtml = submitBtn.innerHTML;
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status"></span>';

                try {
                    const formData = new FormData(form);
                    const response = await fetch(form.action, {
                        method: 'POST',
                        body: formData,
                        headers: {
                            'X-Requested-With': 'XMLHttpRequest'
                        }
                    });

                    if (response.ok) {
                        submitBtn.classList.remove('btn-dark', 'btn-outline-dark');
                        submitBtn.classList.add('btn-success');
                        submitBtn.innerHTML = '<i class="bi bi-check2"></i>';

                        cartBadges.forEach(badge => {
                            let currentCount = parseInt(badge.textContent) || 0;
                            let addedQty = parseInt(formData.get('quantity')) || 1;
                            badge.textContent = currentCount + addedQty;
                            badge.classList.remove('d-none');
                            badge.classList.remove('cart-badge-bounce');
                            void badge.offsetWidth;
                            badge.classList.add('cart-badge-bounce');
                        });

                        showToast('Товар добавлен в корзину!');

                        setTimeout(() => {
                            submitBtn.classList.remove('btn-success');
                            submitBtn.classList.add('btn-dark');
                            submitBtn.innerHTML = originalHtml;
                            submitBtn.disabled = false;
                        }, 1200);
                    } else {
                        form.submit();
                    }
                } catch (err) {
                    console.error('Ошибка добавления в корзину:', err);
                    form.submit();
                }
            }
        });
    });

    // 2. Обработка клика по сердечку (Wishlist Toggle)
    document.addEventListener('click', async (e) => {
        const btn = e.target.closest('.btn-wishlist');
        if (!btn) return;

        e.preventDefault();
        const productId = btn.dataset.productId;
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;

        try {
            const response = await fetch(`/wishlist/toggle/${productId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });

            if (response.status === 401) {
                window.location.href = '/accounts/login/';
                return;
            }

            const data = await response.json();
            if (data.status === 'ok') {
                const icon = btn.querySelector('i');
                if (data.is_favorite) {
                    btn.classList.add('active');
                    icon.className = 'bi bi-heart-fill';
                    showToast('Добавлено в избранное');
                } else {
                    btn.classList.remove('active');
                    icon.className = 'bi bi-heart';
                    showToast('Удалено из избранного');

                    const wishCard = document.getElementById(`wishlist-item-${productId}`);
                    if (wishCard) {
                        wishCard.style.transition = 'all 0.3s ease';
                        wishCard.style.opacity = '0';
                        wishCard.style.transform = 'scale(0.8)';
                        setTimeout(() => wishCard.remove(), 300);
                    }
                }

                const wishBadges = [
                    document.querySelector('#wishlist-count-badge'),
                    document.querySelector('#wishlist-count-badge-mob')
                ].filter(Boolean);

                wishBadges.forEach(badge => {
                    badge.textContent = data.total_count;
                    if (data.total_count > 0) {
                        badge.classList.remove('d-none');
                    } else {
                        badge.classList.add('d-none');
                    }
                });
            }
        } catch (err) {
            console.error('Ошибка добавления в избранное:', err);
        }
    });

    // 3. Функция Toast-уведомлений
    function showToast(message) {
        let container = document.querySelector('.toast-container-custom');
        if (!container) {
            container = document.createElement('div');
            container.className = 'toast-container-custom';
            document.body.appendChild(container);
        }

        const toast = document.createElement('div');
        toast.className = 'custom-toast';
        toast.innerHTML = `<i class="bi bi-check-circle-fill text-warning fs-5"></i><span>${message}</span>`;
        container.appendChild(toast);

        setTimeout(() => toast.classList.add('show'), 50);
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }
});