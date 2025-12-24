// Проверка статуса заявок

document.addEventListener('DOMContentLoaded', function() {
    const checkStatusBtn = document.getElementById('check-status-btn');
    const statusModal = document.getElementById('status-modal');
    const closeModalBtn = document.getElementById('close-status-modal');
    const statusCheckForm = document.getElementById('status-check-form');
    const modalOverlay = statusModal?.querySelector('.status-modal-overlay');

    // Открытие модального окна
    if (checkStatusBtn) {
        checkStatusBtn.addEventListener('click', function(e) {
            e.preventDefault();
            openStatusModal();
        });
    }

    // Закрытие модального окна
    if (closeModalBtn) {
        closeModalBtn.addEventListener('click', closeStatusModal);
    }

    if (modalOverlay) {
        modalOverlay.addEventListener('click', closeStatusModal);
    }

    // Закрытие по Escape
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && statusModal?.classList.contains('active')) {
            closeStatusModal();
        }
    });

    // Обработка формы поиска
    if (statusCheckForm) {
        statusCheckForm.addEventListener('submit', function(e) {
            e.preventDefault();
            checkRequestsStatus();
        });
    }
});

function openStatusModal() {
    const statusModal = document.getElementById('status-modal');
    if (statusModal) {
        statusModal.classList.add('active');
        document.body.style.overflow = 'hidden';

        // Очищаем форму и результаты
        document.getElementById('status-phone').value = '';
        document.getElementById('status-email').value = '';
        showEmptyState();
    }
}

function closeStatusModal() {
    const statusModal = document.getElementById('status-modal');
    if (statusModal) {
        statusModal.classList.remove('active');
        document.body.style.overflow = '';
    }
}

function showEmptyState() {
    const resultsContainer = document.getElementById('status-results');
    if (resultsContainer) {
        resultsContainer.innerHTML = `
            <div class="status-empty">
                <i class="fas fa-clipboard-list"></i>
                <p>Введите данные справа для поиска ваших заявок</p>
            </div>
        `;
    }
}

async function checkRequestsStatus() {
    const phone = document.getElementById('status-phone').value.trim();
    const email = document.getElementById('status-email').value.trim();
    const resultsContainer = document.getElementById('status-results');

    if (!phone || !email) {
        showNotification('Заполните все поля', 'error');
        return;
    }

    // Показываем загрузку
    resultsContainer.innerHTML = `
        <div class="status-empty">
            <i class="fas fa-spinner fa-spin"></i>
            <p>Поиск ваших заявок...</p>
        </div>
    `;

    try {
        const response = await fetch('/api/check-status', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ phone, email })
        });

        if (!response.ok) {
            throw new Error('Ошибка при поиске заявок');
        }

        const data = await response.json();

        if (data.requests && data.requests.length > 0) {
            displayRequests(data.requests);
        } else {
            resultsContainer.innerHTML = `
                <div class="status-empty">
                    <i class="fas fa-inbox"></i>
                    <p>Заявок с указанными данными не найдено</p>
                    <p style="font-size: 0.875rem; margin-top: 0.5rem;">
                        Проверьте правильность введенных данных
                    </p>
                </div>
            `;
        }
    } catch (error) {
        console.error('Ошибка:', error);
        resultsContainer.innerHTML = `
            <div class="status-empty">
                <i class="fas fa-exclamation-triangle"></i>
                <p style="color: #ef4444;">Ошибка при поиске заявок</p>
                <p style="font-size: 0.875rem; margin-top: 0.5rem;">
                    Попробуйте позже
                </p>
            </div>
        `;
    }
}

function displayRequests(requests) {
    const resultsContainer = document.getElementById('status-results');

    if (!resultsContainer) return;

    resultsContainer.innerHTML = '';

    requests.forEach(request => {
        const card = createRequestCard(request);
        resultsContainer.appendChild(card);
    });
}

function createRequestCard(request) {
    const card = document.createElement('div');
    card.className = 'status-request-card';

    const statusText = getStatusText(request.status);
    const statusIcon = getStatusIcon(request.status);
    const statusClass = request.status || 'new';

    card.innerHTML = `
        <div class="status-request-header">
            <span class="status-request-id">Заявка #${request.id}</span>
            <span class="status-badge ${statusClass}">
                ${statusIcon} ${statusText}
            </span>
        </div>
        
        <div class="status-request-date">
            <i class="fas fa-calendar"></i>
            ${formatDate(request.date)}
        </div>
        
        ${request.message ? `
            <div class="status-request-message">
                <strong>Ваш запрос:</strong><br>
                ${escapeHtml(request.message)}
            </div>
        ` : ''}
    `;

    return card;
}

function getStatusText(status) {
    const statuses = {
        'new': 'Новая',
        'in_progress': 'В работе',
        'completed': 'Завершена',
        'cancelled': 'Отменена'
    };
    return statuses[status] || 'Неизвестно';
}

function getStatusIcon(status) {
    const icons = {
        'new': '🆕',
        'in_progress': '⏳',
        'completed': '✅',
        'cancelled': '❌'
    };
    return icons[status] || '❓';
}

function formatDate(dateString) {
    const date = new Date(dateString);
    const options = {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    };
    return date.toLocaleDateString('ru-RU', options);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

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