// Плавная прокрутка для навигационных ссылок
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        e.preventDefault();
        const targetId = this.getAttribute('href');
        if (targetId === '#') return;

        const targetElement = document.querySelector(targetId);
        if (targetElement) {
            const headerHeight = document.querySelector('nav').offsetHeight;
            const targetPosition = targetElement.offsetTop - headerHeight;

            window.scrollTo({
                top: targetPosition,
                behavior: 'smooth'
            });

            const navMenu = document.querySelector('.nav-menu');
            if (navMenu && navMenu.classList.contains('active')) {
                navMenu.classList.remove('active');
                mobileMenuBtn.innerHTML = '<i class="fas fa-bars"></i>';
            }
        }
    });
});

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

// Эффект для навигации при скролле
window.addEventListener('scroll', function() {
    const nav = document.querySelector('nav');
    if (window.scrollY > 100) {
        nav.classList.add('scrolled');
    } else {
        nav.classList.remove('scrolled');
    }
});

// Загрузка новостей
async function loadNews() {
    console.log('🔄 Начинаем загрузку новостей...');

    try {
        const blogGrid = document.getElementById('blog-grid');

        if (!blogGrid) {
            console.error('❌ Элемент blog-grid не найден!');
            return 0;
        }

        console.log('📡 Отправляем запрос к /api/news...');
        const response = await fetch('/api/news');

        console.log('📥 Получен ответ:', response.status, response.statusText);

        if (!response.ok) {
            console.error('❌ Ошибка API:', response.statusText);
            blogGrid.innerHTML = '<p style="grid-column: 1/-1; text-align: center; color: #ff6347;">Ошибка загрузки статей</p>';
            return 0;
        }

        const news = await response.json();
        console.log('📦 Получены данные:', news);

        if (!news || news.length === 0) {
            console.log('⚠️ Нет статей в базе данных');
            blogGrid.innerHTML = '<p style="grid-column: 1/-1; text-align: center; color: #6b7280;">Пока нет опубликованных статей</p>';
            return 0;
        }

        console.log(`✅ Найдено статей: ${news.length}`);
        blogGrid.innerHTML = '';

        news.forEach((item, index) => {
            console.log(`📝 Создаем карточку ${index + 1}:`, item.title);

            const blogCard = document.createElement('div');
            blogCard.className = 'blog-card';

            const date = new Date(item.date);
            const formattedDate = date.toLocaleDateString('ru-RU', {
                day: 'numeric',
                month: 'long',
                year: 'numeric'
            });

            const articleTitle = item.title || 'Статья от ' + formattedDate;
            const articleExcerpt = item.excerpt || 'Краткое описание не предоставлено.';
            const articleType = item.type || 'link';

            if (articleType === 'full') {
                blogCard.innerHTML = `
                    <p class="blog-date">${formattedDate}</p>
                    <h3>${articleTitle}</h3>
                    <p class="blog-excerpt">${articleExcerpt}</p>
                    <button class="read-more open-modal-btn" data-article-id="${item.id}">Читать дальше</button>
                `;
            } else {
                blogCard.innerHTML = `
                    <p class="blog-date">${formattedDate}</p>
                    <h3>${articleTitle}</h3>
                    <p class="blog-excerpt">${articleExcerpt}</p>
                    <a href="${item.url}" target="_blank" class="read-more">Читать дальше</a>
                `;
            }

            blogGrid.appendChild(blogCard);
        });

        console.log('✅ Все карточки созданы');
        setupModalHandlers();

        return news.length;

    } catch (error) {
        console.error('❌ КРИТИЧЕСКАЯ ОШИБКА:', error);
        const blogGrid = document.getElementById('blog-grid');
        if (blogGrid) {
            blogGrid.innerHTML = `<p style="grid-column: 1/-1; text-align: center; color: #ff6347;">Ошибка: ${error.message}</p>`;
        }
        return 0;
    }
}

// Настройка обработчиков модальных окон
function setupModalHandlers() {
    const modalButtons = document.querySelectorAll('.open-modal-btn');
    console.log(`🔘 Найдено кнопок модальных окон: ${modalButtons.length}`);

    modalButtons.forEach(button => {
        button.addEventListener('click', async function() {
            const articleId = parseInt(this.getAttribute('data-article-id'));
            console.log(`📖 Открываем статью ID: ${articleId}`);
            await openArticleModal(articleId);
        });
    });
}

// Открытие модального окна
async function openArticleModal(articleId) {
    try {
        console.log(`📡 Загружаем статью ID: ${articleId}`);
        const response = await fetch(`/api/article/${articleId}`);

        if (!response.ok) {
            alert('Ошибка загрузки статьи');
            return;
        }

        const article = await response.json();
        console.log('✅ Статья загружена:', article.title);

        const modal = document.createElement('div');
        modal.className = 'article-modal';
        modal.innerHTML = `
            <div class="article-modal-overlay"></div>
            <div class="article-modal-content">
                <button class="article-modal-close">&times;</button>
                <div class="article-modal-header">
                    <p class="article-modal-date">${new Date(article.date).toLocaleDateString('ru-RU', {
                        day: 'numeric',
                        month: 'long',
                        year: 'numeric'
                    })}</p>
                    <h2 class="article-modal-title">${article.title}</h2>
                </div>
                <div class="article-modal-body">
                    ${formatArticleContent(article.content)}
                </div>
            </div>
        `;

        document.body.appendChild(modal);
        document.body.style.overflow = 'hidden';

        setTimeout(() => {
            modal.classList.add('active');
        }, 10);

        const closeBtn = modal.querySelector('.article-modal-close');
        const overlay = modal.querySelector('.article-modal-overlay');

        closeBtn.addEventListener('click', () => closeArticleModal(modal));
        overlay.addEventListener('click', () => closeArticleModal(modal));

        const escHandler = (e) => {
            if (e.key === 'Escape') {
                closeArticleModal(modal);
                document.removeEventListener('keydown', escHandler);
            }
        };
        document.addEventListener('keydown', escHandler);

    } catch (error) {
        console.error('❌ Ошибка загрузки статьи:', error);
        alert('Ошибка загрузки статьи');
    }
}

// Закрытие модального окна
function closeArticleModal(modal) {
    modal.classList.remove('active');
    setTimeout(() => {
        modal.remove();
        document.body.style.overflow = '';
    }, 300);
}

// Форматирование содержимого
function formatArticleContent(content) {
    if (!content) return '<p>Содержимое статьи отсутствует.</p>';

    const paragraphs = content.split('\n\n').filter(p => p.trim());
    return paragraphs.map(p => `<p>${p.trim()}</p>`).join('');
}

// Настройка слайдера
function setupSlider(articleCount) {
    const blogGrid = document.getElementById('blog-grid');
    const prevBtn = document.getElementById('slider-prev');
    const nextBtn = document.getElementById('slider-next');

    if (!blogGrid || !prevBtn || !nextBtn || articleCount <= 3) {
        if (prevBtn) prevBtn.style.display = 'none';
        if (nextBtn) nextBtn.style.display = 'none';
        return;
    }

    prevBtn.style.display = 'flex';
    nextBtn.style.display = 'flex';

    const firstCard = blogGrid.querySelector('.blog-card');
    if (!firstCard) return;

    const cardWidth = firstCard.offsetWidth;
    const computedStyle = getComputedStyle(blogGrid);
    const gap = parseFloat(computedStyle.gap) || 32;
    const scrollStep = cardWidth + gap;

    const updateNavButtons = () => {
        prevBtn.classList.toggle('disabled', blogGrid.scrollLeft < 5);
        const maxScroll = blogGrid.scrollWidth - blogGrid.clientWidth;
        nextBtn.classList.toggle('disabled', blogGrid.scrollLeft >= maxScroll - 5);
    };

    prevBtn.addEventListener('click', () => {
        if (!prevBtn.classList.contains('disabled')) {
            blogGrid.scrollBy({ left: -scrollStep, behavior: 'smooth' });
        }
    });

    nextBtn.addEventListener('click', () => {
        if (!nextBtn.classList.contains('disabled')) {
            blogGrid.scrollBy({ left: scrollStep, behavior: 'smooth' });
        }
    });

    blogGrid.addEventListener('scroll', updateNavButtons);
    setTimeout(updateNavButtons, 100);
    window.addEventListener('resize', () => setTimeout(updateNavButtons, 50));
}

// Инициализация глобальной переменной для токена капчи
window.captchaToken = null;

// ОБРАБОТКА ФОРМЫ ЗАЯВКИ
document.addEventListener('DOMContentLoaded', async function() {
    console.log('🚀 Страница загружена, запускаем инициализацию...');

    // Загружаем новости
    const articleCount = await loadNews();

    // Настраиваем слайдер
    setupSlider(articleCount);

    // Анимация для статистики
    setTimeout(() => {
        document.querySelectorAll('.stat').forEach((stat, index) => {
            setTimeout(() => {
                stat.classList.add('animate-in');
            }, index * 100);
        });
    }, 500);

    // Анимация для преимуществ
    setTimeout(() => {
        document.querySelectorAll('.feature-item').forEach((item, index) => {
            setTimeout(() => {
                item.classList.add('animate-in');
            }, index * 100);
        });
    }, 700);

    console.log('✅ Инициализация завершена');

    // ОБРАБОТЧИК ФОРМЫ ЗАЯВКИ
    const requestForm = document.getElementById('request-form');

    if (requestForm) {
        requestForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            console.log('📝 Попытка отправки формы');
            console.log('🔐 Токен капчи:', window.captchaToken);

            // ПРОВЕРКА КАПЧИ
            if (!window.captchaToken) {
                console.error('❌ Токен капчи отсутствует');
                showNotification('Пожалуйста, пройдите проверку "Я не робот"', 'error');
                return;
            }

            // Получаем данные формы
            const formData = {
                name: document.getElementById('request-name').value.trim(),
                phone: document.getElementById('request-phone').value.trim(),
                email: document.getElementById('request-email').value.trim(),
                message: document.getElementById('request-message').value.trim(),
                date: new Date().toISOString(),
                captchaToken: window.captchaToken  // Правильное имя поля
            };

            console.log('📤 Отправка данных:', {
                ...formData,
                captchaToken: formData.captchaToken ? formData.captchaToken.substring(0, 20) + '...' : 'отсутствует'
            });

            // Отключаем кнопку
            const submitBtn = requestForm.querySelector('.request-submit-btn');
            const originalText = submitBtn.textContent;
            submitBtn.disabled = true;
            submitBtn.textContent = 'Отправка...';

            try {
                const response = await fetch('/api/submit-request', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(formData)
                });

                console.log('📥 Ответ сервера:', response.status);

                const result = await response.json();
                console.log('📦 Данные ответа:', result);

                if (response.ok) {
                    showNotification('Заявка отправлена! Мы свяжемся с вами в ближайшее время.', 'success');
                    requestForm.reset();

                    // Сброс капчи
                    window.captchaToken = null;
                    if (window.smartCaptcha) {
                        window.smartCaptcha.reset();
                        console.log('🔄 Капча сброшена');
                    }
                } else {
                    showNotification(result.error || 'Ошибка отправки. Попробуйте позже.', 'error');
                }
            } catch (error) {
                console.error('❌ Ошибка:', error);
                showNotification('Ошибка соединения. Проверьте интернет.', 'error');
            } finally {
                submitBtn.disabled = false;
                submitBtn.textContent = originalText;
            }
        });
    }
});

// Показ уведомлений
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
    }, 5000);
}

// ПЕРЕКЛЮЧАТЕЛЬ ЗАГОЛОВКА ФОРМЫ
document.addEventListener('DOMContentLoaded', function() {
    const formTitles = [
        {
            title: 'Оставить заявку',
            button: 'Отправить заявку',
            emailPlaceholder: 'Email',
            emailType: 'email'
        },
        {
            title: 'Заказать звонок',
            button: 'Заказать звонок',
            emailPlaceholder: 'Email',
            emailType: 'email'
        },
        {
            title: 'Вызвать мастера',
            button: 'Вызвать мастера',
            emailPlaceholder: 'Адрес',
            emailType: 'text'
        }
    ];

    let currentTitleIndex = 0;

    const formTitleElement = document.getElementById('form-title');
    const submitBtnElement = document.getElementById('submit-btn-text');
    const emailInput = document.getElementById('request-email');
    const prevBtn = document.getElementById('prev-title');
    const nextBtn = document.getElementById('next-title');

    function updateTitle() {
        if (formTitleElement) {
            formTitleElement.style.opacity = '0';
        }
        if (submitBtnElement) {
            submitBtnElement.style.opacity = '0';
        }
        if (emailInput) {
            emailInput.style.opacity = '0';
        }

        setTimeout(() => {
            if (formTitleElement) {
                formTitleElement.textContent = formTitles[currentTitleIndex].title;
                formTitleElement.style.opacity = '1';
            }
            if (submitBtnElement) {
                submitBtnElement.textContent = formTitles[currentTitleIndex].button;
                submitBtnElement.style.opacity = '1';
            }
            if (emailInput) {
                emailInput.placeholder = formTitles[currentTitleIndex].emailPlaceholder;
                emailInput.type = formTitles[currentTitleIndex].emailType;
                emailInput.style.opacity = '1';
            }
        }, 150);
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', function() {
            currentTitleIndex--;
            if (currentTitleIndex < 0) {
                currentTitleIndex = formTitles.length - 1;
            }
            updateTitle();
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', function() {
            currentTitleIndex++;
            if (currentTitleIndex >= formTitles.length) {
                currentTitleIndex = 0;
            }
            updateTitle();
        });
    }
});

// Проверка загрузки капчи
setTimeout(() => {
    console.log('=== ДИАГНОСТИКА КАПЧИ ===');

    // Проверяем контейнер
    const container = document.getElementById('captcha-container');
    console.log('1. Контейнер найден:', !!container);
    if (container) {
        console.log('   - ID:', container.id);
        console.log('   - HTML:', container.innerHTML);
        console.log('   - Видимость:', window.getComputedStyle(container).display);
    }

    // Проверяем API
    console.log('2. window.smartCaptcha:', typeof window.smartCaptcha);

    // Проверяем функцию
    console.log('3. onSmartCaptchaReady:', typeof window.onSmartCaptchaReady);

    // Проверяем токен
    console.log('4. window.captchaToken:', window.captchaToken);

    // Если капча не загрузилась, пробуем загрузить вручную
    if (container && !container.innerHTML && window.smartCaptcha) {
        console.log('⚠️ Попытка ручной инициализации...');
        try {
            window.smartCaptcha.render(container, {
                sitekey: 'ysc1_8S0tnMVs52PxSGFcy5w45tBRoNARpvyVoNPNMndo08521669',
                callback: function(token) {
                    console.log('✅ Капча пройдена (ручная инициализация)');
                    window.captchaToken = token;
                },
                'hl': 'ru'
            });
            console.log('✅ Ручная инициализация успешна');
        } catch (error) {
            console.error('❌ Ошибка ручной инициализации:', error);
        }
    }

    console.log('=========================');
}, 4000);

// ============================================
// ЗАГРУЗКА И ОТОБРАЖЕНИЕ ОТЗЫВОВ
// ============================================

async function loadReviews() {
    console.log('📝 Загружаем отзывы...');

    try {
        const response = await fetch('/api/reviews');

        if (!response.ok) {
            console.error('❌ Ошибка загрузки отзывов:', response.status);
            return;
        }

        const reviews = await response.json();
        console.log('✅ Отзывы загружены:', reviews.length);

        const reviewsList = document.getElementById('reviews-list');
        const reviewsSubtitle = document.querySelector('.reviews-subtitle');

        if (!reviewsList) {
            console.error('❌ Контейнер reviews-list не найден');
            return;
        }

        if (reviews && reviews.length > 0) {
            // Скрываем сообщение "Пока нет отзывов"
            if (reviewsSubtitle) {
                reviewsSubtitle.style.display = 'none';
            }

            // Очищаем контейнер
            reviewsList.innerHTML = '';

            // Отображаем отзывы (максимум 10)
            reviews.slice(0, 10).forEach(review => {
                const reviewCard = createReviewCard(review);
                reviewsList.appendChild(reviewCard);
            });

            console.log('✅ Отзывы отображены');
        } else {
            console.log('ℹ️ Отзывов пока нет');
            if (reviewsSubtitle) {
                reviewsSubtitle.style.display = 'block';
            }
            reviewsList.innerHTML = '';
        }

    } catch (error) {
        console.error('❌ Ошибка при загрузке отзывов:', error);
    }
}

function createReviewCard(review) {
    const card = document.createElement('div');
    card.className = 'review-card';

    // Создаем звезды
    const stars = '⭐'.repeat(review.rating);

    // Форматируем дату
    const date = new Date(review.date);
    const formattedDate = date.toLocaleDateString('ru-RU', {
        day: 'numeric',
        month: 'long',
        year: 'numeric'
    });

    card.innerHTML = `
        <div class="review-header">
            <span class="review-author">${escapeHtml(review.username)}</span>
            <span class="review-rating">${stars}</span>
        </div>
        <p class="review-text">${escapeHtml(review.text)}</p>
        <p class="review-date">${formattedDate}</p>
    `;

    return card;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Загружаем отзывы при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    loadReviews();

    // Обновляем отзывы каждые 30 секунд
    setInterval(loadReviews, 30000);
});