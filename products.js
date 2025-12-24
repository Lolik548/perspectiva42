// Корзина калькулятора
let calculatorCart = [];

// Загрузка динамических товаров
async function loadDynamicProducts() {
    try {
        const response = await fetch('/api/products');

        if (!response.ok) {
            console.error('Ошибка загрузки товаров');
            return;
        }

        const products = await response.json();

        if (!products || products.length === 0) {
            return;
        }

        const dynamicGrid = document.getElementById('dynamic-products');
        dynamicGrid.innerHTML = '';

        products.forEach(product => {
            const card = createProductCard(product);
            dynamicGrid.appendChild(card);
        });

        // Добавляем обработчики для всех кнопок
        setupAddToCalculatorButtons();

    } catch (error) {
        console.error('Ошибка:', error);
    }
}

// Создание карточки товара
function createProductCard(product) {
    const card = document.createElement('div');
    card.className = 'card product-card';
    card.setAttribute('data-name', product.name);
    card.setAttribute('data-price', product.price);

    // Проверяем и исправляем URL изображения
    let imageUrl = product.image;
    if (!imageUrl || imageUrl === '') {
        imageUrl = 'https://images.unsplash.com/photo-1581092921461-eab62e97a780?w=400'; // Изображение по умолчанию
    }

    card.innerHTML = `
        <div class="card-image">
            <img src="${imageUrl}" alt="${product.name}" onerror="this.src='https://images.unsplash.com/photo-1581092921461-eab62e97a780?w=400'">
        </div>
        <div class="card-content">
            <svg width="32" height="32" fill="currentColor" viewBox="0 0 24 24">
                <path d="M20 6h-2.18c.11-.31.18-.65.18-1 0-1.66-1.34-3-3-3-1.05 0-1.96.54-2.5 1.35l-.5.67-.5-.68C10.96 2.54 10.05 2 9 2 7.34 2 6 3.34 6 5c0 .35.07.69.18 1H4c-1.11 0-1.99.89-1.99 2L2 19c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V8c0-1.11-.89-2-2-2zm-5-2c.55 0 1 .45 1 1s-.45 1-1 1-1-.45-1-1 .45-1 1-1zM9 4c.55 0 1 .45 1 1s-.45 1-1 1-1-.45-1-1 .45-1 1-1zm11 15H4v-2h16v2zm0-5H4V8h5.08L7 10.83 8.62 12 11 8.76l1-1.36 1 1.36L15.38 12 17 10.83 14.92 8H20v6z"/>
            </svg>
            <h3>${product.name}</h3>
            <p class="card-description">${product.description}</p>
            <p class="price">${formatPrice(product.price)} ₽</p>
            <button class="btn add-to-calculator">Добавить в калькулятор</button>
        </div>
    `;

    return card;
}

// Форматирование цены
function formatPrice(price) {
    return price.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
}

// Настройка кнопок добавления в калькулятор
function setupAddToCalculatorButtons() {
    const buttons = document.querySelectorAll('.add-to-calculator');

    buttons.forEach(button => {
        button.addEventListener('click', function() {
            const card = this.closest('.product-card');
            const name = card.getAttribute('data-name');
            const price = parseInt(card.getAttribute('data-price'));

            addToCalculator(name, price);
        });
    });
}

// Добавление товара в калькулятор
function addToCalculator(name, price) {
    // Проверяем, есть ли уже этот товар
    const existingItem = calculatorCart.find(item => item.name === name);

    if (existingItem) {
        existingItem.quantity++;
    } else {
        calculatorCart.push({
            name: name,
            price: price,
            quantity: 1
        });
    }

    updateCalculatorDisplay();
    showNotification(`${name} добавлен в калькулятор`, 'success');
}

// Удаление товара из калькулятора
function removeFromCalculator(name) {
    calculatorCart = calculatorCart.filter(item => item.name !== name);
    updateCalculatorDisplay();
}

// Изменение количества товара
function updateQuantity(name, delta) {
    const item = calculatorCart.find(item => item.name === name);

    if (item) {
        item.quantity += delta;

        if (item.quantity <= 0) {
            removeFromCalculator(name);
        } else {
            updateCalculatorDisplay();
        }
    }
}

// Обновление отображения калькулятора
function updateCalculatorDisplay() {
    const itemsContainer = document.getElementById('calculator-items');
    const totalElement = document.getElementById('total-price');
    const orderBtn = document.getElementById('order-btn');
    const clearBtn = document.getElementById('clear-btn');

    if (calculatorCart.length === 0) {
        itemsContainer.innerHTML = '<p class="calculator-empty">Добавьте товары для расчета</p>';
        totalElement.textContent = '0 ₽';
        orderBtn.style.display = 'none';
        clearBtn.style.display = 'none';
        return;
    }

    // Отображаем товары
    itemsContainer.innerHTML = '';

    calculatorCart.forEach(item => {
        const itemElement = document.createElement('div');
        itemElement.className = 'calculator-item';

        const itemTotal = item.price * item.quantity;

        itemElement.innerHTML = `
            <div class="calculator-item-header">
                <span class="calculator-item-name">${item.name}</span>
                <button class="calculator-item-remove" data-name="${item.name}">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <div class="calculator-item-controls">
                <button class="calculator-qty-btn" data-name="${item.name}" data-delta="-1">
                    <i class="fas fa-minus"></i>
                </button>
                <span class="calculator-qty">${item.quantity}</span>
                <button class="calculator-qty-btn" data-name="${item.name}" data-delta="1">
                    <i class="fas fa-plus"></i>
                </button>
            </div>
            <div class="calculator-item-price">${formatPrice(itemTotal)} ₽</div>
        `;

        itemsContainer.appendChild(itemElement);
    });

    // Добавляем обработчики
    itemsContainer.querySelectorAll('.calculator-item-remove').forEach(btn => {
        btn.addEventListener('click', function() {
            const name = this.getAttribute('data-name');
            removeFromCalculator(name);
        });
    });

    itemsContainer.querySelectorAll('.calculator-qty-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const name = this.getAttribute('data-name');
            const delta = parseInt(this.getAttribute('data-delta'));
            updateQuantity(name, delta);
        });
    });

    // Вычисляем итого
    const total = calculatorCart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    totalElement.textContent = formatPrice(total) + ' ₽';

    // Показываем кнопки
    orderBtn.style.display = 'flex';
    clearBtn.style.display = 'flex';
}

// Очистка калькулятора
function clearCalculator() {
    calculatorCart = [];
    updateCalculatorDisplay();
    showNotification('Калькулятор очищен', 'success');
}

// Оформление заказа
async function placeOrder() {
    if (calculatorCart.length === 0) {
        showNotification('Добавьте товары в калькулятор', 'error');
        return;
    }

    const total = calculatorCart.reduce((sum, item) => sum + (item.price * item.quantity), 0);

    // Формируем описание заказа
    let orderDescription = 'Заказ:\n';
    calculatorCart.forEach(item => {
        orderDescription += `${item.name} x${item.quantity} = ${formatPrice(item.price * item.quantity)} ₽\n`;
    });
    orderDescription += `\nИтого: ${formatPrice(total)} ₽`;

    // Запрашиваем контактные данные
    const name = prompt('Введите ваше имя:');
    if (!name) return;

    const phone = prompt('Введите ваш телефон:');
    if (!phone) return;

    const email = prompt('Введите ваш email (необязательно):');

    try {
        const response = await fetch('/api/submit-request', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                name: name,
                phone: phone,
                email: email || '',
                message: orderDescription,
                date: new Date().toISOString()
            })
        });

        if (response.ok) {
            showNotification('Заказ успешно оформлен! Мы свяжемся с вами в ближайшее время.', 'success');
            clearCalculator();
        } else {
            showNotification('Ошибка оформления заказа. Попробуйте позже.', 'error');
        }
    } catch (error) {
        console.error('Ошибка:', error);
        showNotification('Ошибка соединения. Проверьте интернет.', 'error');
    }
}

// Уведомления
function showNotification(message, type = 'success') {
    const oldNotification = document.querySelector('.form-notification');
    if (oldNotification) {
        oldNotification.remove();
    }

    const notification = document.createElement('div');
    notification.className = `form-notification ${type}`;

    const iconSvg = type === 'success'
        ? '<svg class="form-notification-icon success" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>'
        : '<svg class="form-notification-icon error" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd"/></svg>';

    notification.innerHTML = `
        ${iconSvg}
        <span class="form-notification-text">${message}</span>
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.classList.add('show');
    }, 10);

    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    // Загружаем динамические товары
    loadDynamicProducts();

    // Настраиваем кнопки для константных товаров
    setupAddToCalculatorButtons();

    // Обработчик кнопки "Оформить заказ"
    document.getElementById('order-btn').addEventListener('click', placeOrder);

    // Обработчик кнопки "Очистить"
    document.getElementById('clear-btn').addEventListener('click', clearCalculator);

    // Мобильное меню
    const mobileMenuBtn = document.querySelector('.mobile-menu-btn');
    const navMenu = document.querySelector('.nav-menu');

    if (mobileMenuBtn && navMenu) {
        mobileMenuBtn.addEventListener('click', function() {
            navMenu.classList.toggle('active');
            this.innerHTML = navMenu.classList.contains('active')
                ? '<i class="fas fa-times"></i>'
                : '<i class="fas fa-bars"></i>';
        });
    }
});