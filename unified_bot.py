import telebot
import json
import os
import time
from datetime import datetime
import re

# --- КОНФИГУРАЦИЯ ---
BOT_TOKEN = '8478406726:AAFaivWlmGfGMa2YegtlGejKAiIODE1fKag'  # Ваш токен
ACCESS_PASSWORD = '12345'
NEWS_FILE = 'news.json'
PRODUCTS_FILE = 'products.json'
AUTH_FILE = 'authorized_unified_users.json'
USER_STATES_FILE = 'unified_user_states.json'

bot = telebot.TeleBot(BOT_TOKEN)


# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---

def load_json(filename, default_data):
    """Загружает данные из JSON файла"""
    if not os.path.exists(filename):
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(default_data, f, ensure_ascii=False, indent=4)
        return default_data
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return default_data


def save_json(filename, data):
    """Сохраняет данные в JSON файл"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def is_user_authorized(user_id):
    """Проверяет авторизацию пользователя"""
    authorized_users = load_json(AUTH_FILE, [])
    return user_id in authorized_users


def authorize_user(user_id):
    """Авторизует пользователя"""
    authorized_users = load_json(AUTH_FILE, [])
    if user_id not in authorized_users:
        authorized_users.append(user_id)
        save_json(AUTH_FILE, authorized_users)


def get_user_state(user_id):
    """Получает состояние пользователя"""
    states = load_json(USER_STATES_FILE, {})
    return states.get(str(user_id), None)


def set_user_state(user_id, state):
    """Устанавливает состояние пользователя"""
    states = load_json(USER_STATES_FILE, {})
    states[str(user_id)] = state
    save_json(USER_STATES_FILE, states)


def clear_user_state(user_id):
    """Очищает состояние пользователя"""
    states = load_json(USER_STATES_FILE, {})
    if str(user_id) in states:
        del states[str(user_id)]
        save_json(USER_STATES_FILE, states)


# --- ГЛАВНОЕ МЕНЮ ---

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    user_id = message.from_user.id

    if is_user_authorized(user_id):
        markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.row('📝 Создать статью', '🔗 Добавить ссылку')
        markup.row('➕ Добавить товар', '📚 Список товаров')
        markup.row('📋 Список статей', '🗑️ Удалить товар')
        markup.row('❌ Отмена')

        bot.send_message(
            message.chat.id,
            "👋 *Добро пожаловать в панель управления!*\n\n"
            "*📰 Управление новостями:*\n"
            "📝 Создать статью - написать статью прямо в боте\n"
            "🔗 Добавить ссылку - добавить ссылку на внешнюю статью\n"
            "📋 Список статей - посмотреть все статьи\n\n"
            "*🛒 Управление товарами:*\n"
            "➕ Добавить товар - добавить новый товар\n"
            "📚 Список товаров - посмотреть все товары\n"
            "🗑️ Удалить товар - удалить товар\n\n"
            "❌ Отмена - отменить текущее действие",
            parse_mode="Markdown",
            reply_markup=markup
        )
    else:
        bot.send_message(
            message.chat.id,
            "🔒 Для доступа отправьте пароль:"
        )


@bot.message_handler(commands=['cancel'])
def cancel_action(message):
    clear_user_state(message.from_user.id)
    bot.send_message(message.chat.id, "❌ Действие отменено.")
    send_welcome(message)


# --- ОБРАБОТЧИК ФОТОГРАФИЙ ---

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    """Обработчик фотографий"""
    user_id = message.from_user.id

    if not is_user_authorized(user_id):
        bot.send_message(message.chat.id, "🔒 Сначала авторизуйтесь, отправив пароль.")
        return

    state = get_user_state(user_id)

    if state and state['action'] == 'add_product' and state['step'] == 'image':
        # Получаем файл с максимальным разрешением
        file_id = message.photo[-1].file_id
        file_info = bot.get_file(file_id)

        # Скачиваем файл
        downloaded_file = bot.download_file(file_info.file_path)

        # Создаем папку для изображений если её нет
        if not os.path.exists('images'):
            os.makedirs('images')

        # Генерируем уникальное имя файла
        filename = f"product_{int(time.time())}_{user_id}.jpg"
        filepath = os.path.join('images', filename)

        # Сохраняем файл
        with open(filepath, 'wb') as new_file:
            new_file.write(downloaded_file)

        # Сохраняем относительный путь
        state['data']['image'] = f'/images/{filename}'
        save_product(user_id, state['data'])
        clear_user_state(user_id)
        send_welcome(message)
    else:
        bot.send_message(
            message.chat.id,
            "Отправьте фото на этапе добавления изображения товара."
        )


# --- ОБРАБОТЧИК ТЕКСТОВЫХ СООБЩЕНИЙ ---

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    user_id = message.from_user.id
    text = message.text.strip()

    # Проверка авторизации
    if not is_user_authorized(user_id):
        if text == ACCESS_PASSWORD:
            authorize_user(user_id)
            bot.send_message(message.chat.id, "✅ Пароль принят!")
            send_welcome(message)
        else:
            bot.send_message(message.chat.id, "❌ Неверный пароль. Попробуйте снова.")
        return

    # Обработка кнопок главного меню
    if text == '📝 Создать статью':
        start_article_creation(message)
        return
    elif text == '🔗 Добавить ссылку':
        start_link_addition(message)
        return
    elif text == '📋 Список статей':
        show_articles_list(message)
        return
    elif text == '➕ Добавить товар':
        start_product_addition(message)
        return
    elif text == '📚 Список товаров':
        show_products_list(message)
        return
    elif text == '🗑️ Удалить товар':
        start_product_deletion(message)
        return
    elif text == '❌ Отмена':
        cancel_action(message)
        return

    # Обработка состояний пользователя
    state = get_user_state(user_id)

    if state:
        if state['action'] == 'create_article':
            handle_article_creation(message, state)
        elif state['action'] == 'add_link':
            handle_link_addition(message, state)
        elif state['action'] == 'add_product':
            handle_product_addition(message, state)
        elif state['action'] == 'delete_product':
            handle_product_deletion(message, state)
    else:
        bot.send_message(message.chat.id, "Используйте кнопки меню для навигации.")


# ============================================
# РАЗДЕЛ: УПРАВЛЕНИЕ СТАТЬЯМИ
# ============================================

def start_article_creation(message):
    """Начинает процесс создания статьи"""
    set_user_state(message.from_user.id, {
        'action': 'create_article',
        'step': 'title',
        'data': {}
    })

    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row('❌ Отмена')

    bot.send_message(
        message.chat.id,
        "📝 *Создание новой статьи*\n\n"
        "Шаг 1/3: Введите *название* статьи:",
        parse_mode="Markdown",
        reply_markup=markup
    )


def handle_article_creation(message, state):
    """Обрабатывает шаги создания статьи"""
    user_id = message.from_user.id
    text = message.text.strip()

    if state['step'] == 'title':
        state['data']['title'] = text
        state['step'] = 'excerpt'
        set_user_state(user_id, state)

        bot.send_message(
            message.chat.id,
            "✅ Название сохранено!\n\n"
            "Шаг 2/3: Введите *краткое описание* статьи (2-3 предложения):",
            parse_mode="Markdown"
        )

    elif state['step'] == 'excerpt':
        state['data']['excerpt'] = text
        state['step'] = 'content'
        set_user_state(user_id, state)

        bot.send_message(
            message.chat.id,
            "✅ Описание сохранено!\n\n"
            "Шаг 3/3: Введите *полный текст* статьи:\n"
            "(Можете отправить несколько сообщений. Когда закончите, отправьте: *Готово*)",
            parse_mode="Markdown"
        )

    elif state['step'] == 'content':
        if text.lower() == 'готово':
            save_article(user_id, state['data'], article_type='full')
            clear_user_state(user_id)
            send_welcome(message)
        else:
            if 'content' not in state['data']:
                state['data']['content'] = text
            else:
                state['data']['content'] += '\n\n' + text
            set_user_state(user_id, state)

            bot.send_message(
                message.chat.id,
                f"✅ Добавлено {len(text)} символов.\n"
                f"Всего: {len(state['data']['content'])} символов.\n\n"
                "Продолжайте писать или отправьте: *Готово*",
                parse_mode="Markdown"
            )


def start_link_addition(message):
    """Начинает процесс добавления ссылки"""
    set_user_state(message.from_user.id, {
        'action': 'add_link',
        'step': 'title',
        'data': {}
    })

    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row('❌ Отмена')

    bot.send_message(
        message.chat.id,
        "🔗 *Добавление ссылки на статью*\n\n"
        "Шаг 1/3: Введите *название* статьи:",
        parse_mode="Markdown",
        reply_markup=markup
    )


def handle_link_addition(message, state):
    """Обрабатывает шаги добавления ссылки"""
    user_id = message.from_user.id
    text = message.text.strip()

    if state['step'] == 'title':
        state['data']['title'] = text
        state['step'] = 'excerpt'
        set_user_state(user_id, state)

        bot.send_message(
            message.chat.id,
            "✅ Название сохранено!\n\n"
            "Шаг 2/3: Введите *краткое описание* статьи:",
            parse_mode="Markdown"
        )

    elif state['step'] == 'excerpt':
        state['data']['excerpt'] = text
        state['step'] = 'url'
        set_user_state(user_id, state)

        bot.send_message(
            message.chat.id,
            "✅ Описание сохранено!\n\n"
            "Шаг 3/3: Отправьте *ссылку* на статью:",
            parse_mode="Markdown"
        )

    elif state['step'] == 'url':
        url_pattern = re.compile(r'https?://[^\s]+')
        if url_pattern.match(text):
            state['data']['url'] = text
            save_article(user_id, state['data'], article_type='link')
            clear_user_state(user_id)
            send_welcome(message)
        else:
            bot.send_message(
                message.chat.id,
                "❌ Это не похоже на ссылку. Попробуйте еще раз:"
            )


def save_article(user_id, data, article_type):
    """Сохраняет статью в базу данных"""
    current_news = load_json(NEWS_FILE, [])

    new_article = {
        'id': len(current_news) + 1,
        'type': article_type,
        'title': data['title'],
        'excerpt': data['excerpt'],
        'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    if article_type == 'full':
        new_article['content'] = data['content']
    else:
        new_article['url'] = data['url']

    current_news.insert(0, new_article)
    save_json(NEWS_FILE, current_news)

    bot.send_message(
        user_id,
        f"✅ *Статья успешно опубликована!*\n\n"
        f"📝 Название: {data['title']}\n"
        f"📊 Тип: {'Полная статья' if article_type == 'full' else 'Ссылка'}\n"
        f"📚 Всего статей: {len(current_news)}",
        parse_mode="Markdown"
    )


def show_articles_list(message):
    """Показывает список всех статей"""
    news = load_json(NEWS_FILE, [])

    if not news:
        bot.send_message(message.chat.id, "📚 Пока нет опубликованных статей.")
        return

    response = "📚 *Список статей:*\n\n"
    for i, article in enumerate(news[:10], 1):
        article_type = "📝" if article.get('type') == 'full' else "🔗"
        response += f"{i}. {article_type} {article['title']}\n"
        response += f"   📅 {article['date']}\n\n"

    if len(news) > 10:
        response += f"...и еще {len(news) - 10} статей"

    bot.send_message(message.chat.id, response, parse_mode="Markdown")


# ============================================
# РАЗДЕЛ: УПРАВЛЕНИЕ ТОВАРАМИ
# ============================================

def start_product_addition(message):
    """Начинает процесс добавления товара"""
    set_user_state(message.from_user.id, {
        'action': 'add_product',
        'step': 'name',
        'data': {}
    })

    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row('❌ Отмена')

    bot.send_message(
        message.chat.id,
        "➕ *Добавление нового товара*\n\n"
        "Шаг 1/4: Введите *название* товара:",
        parse_mode="Markdown",
        reply_markup=markup
    )


def handle_product_addition(message, state):
    """Обрабатывает шаги добавления товара"""
    user_id = message.from_user.id
    text = message.text.strip()

    if state['step'] == 'name':
        state['data']['name'] = text
        state['step'] = 'description'
        set_user_state(user_id, state)

        bot.send_message(
            message.chat.id,
            "✅ Название сохранено!\n\n"
            "Шаг 2/4: Введите *описание* товара:",
            parse_mode="Markdown"
        )

    elif state['step'] == 'description':
        state['data']['description'] = text
        state['step'] = 'price'
        set_user_state(user_id, state)

        bot.send_message(
            message.chat.id,
            "✅ Описание сохранено!\n\n"
            "Шаг 3/4: Введите *цену* товара (только число, например: 15000):",
            parse_mode="Markdown"
        )

    elif state['step'] == 'price':
        try:
            price = int(text.replace(' ', ''))
            state['data']['price'] = price
            state['step'] = 'image'
            set_user_state(user_id, state)

            bot.send_message(
                message.chat.id,
                "✅ Цена сохранена!\n\n"
                "Шаг 4/4: Отправьте *изображение* товара:\n"
                "📷 Можете отправить фото напрямую\n"
                "🔗 Или введите URL изображения",
                parse_mode="Markdown"
            )
        except ValueError:
            bot.send_message(
                message.chat.id,
                "❌ Неверный формат цены. Введите только число:"
            )

    elif state['step'] == 'image':
        if text.startswith('http://') or text.startswith('https://'):
            # Проверяем, что это прямая ссылка на изображение
            image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']
            is_valid_image = (
                    any(text.lower().endswith(ext) for ext in image_extensions) or
                    'images.unsplash.com' in text.lower() or
                    'cdn.pixabay.com' in text.lower() or
                    'images.pexels.com' in text.lower() or
                    'i.imgur.com' in text.lower() or
                    'placeholder.com' in text.lower()
            )

            if is_valid_image:
                state['data']['image'] = text
                save_product(user_id, state['data'])
                clear_user_state(user_id)
                send_welcome(message)
            else:
                bot.send_message(
                    message.chat.id,
                    "⚠️ URL должен быть прямой ссылкой на изображение!\n\n"
                    "✅ Правильные примеры:\n"
                    "• https://images.unsplash.com/photo-123?w=400\n"
                    "• https://i.imgur.com/abc123.jpg\n"
                    "• https://example.com/image.png\n\n"
                    "❌ Неправильно:\n"
                    "• https://unsplash.com/photos/abc\n"
                    "• https://google.com/images?q=...\n\n"
                    "Или отправьте фото напрямую 📷"
                )
        else:
            bot.send_message(
                message.chat.id,
                "❌ URL должен начинаться с http:// или https://\n"
                "Или отправьте фото напрямую 📷"
            )


def save_product(user_id, data):
    """Сохраняет товар в базу данных"""
    current_products = load_json(PRODUCTS_FILE, [])

    new_product = {
        'id': len(current_products) + 1,
        'name': data['name'],
        'description': data['description'],
        'price': data['price'],
        'image': data['image'],
        'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    current_products.append(new_product)
    save_json(PRODUCTS_FILE, current_products)

    bot.send_message(
        user_id,
        f"✅ *Товар успешно добавлен!*\n\n"
        f"📦 Название: {data['name']}\n"
        f"💰 Цена: {data['price']:,} ₽\n"
        f"📊 Всего товаров: {len(current_products)}",
        parse_mode="Markdown"
    )


def show_products_list(message):
    """Показывает список всех товаров"""
    products = load_json(PRODUCTS_FILE, [])

    if not products:
        bot.send_message(message.chat.id, "📦 Пока нет добавленных товаров.")
        return

    response = "📚 *Список товаров:*\n\n"
    for i, product in enumerate(products, 1):
        response += f"{i}. {product['name']}\n"
        response += f"   💰 {product['price']:,} ₽\n"
        response += f"   📅 {product['date']}\n\n"

    bot.send_message(message.chat.id, response, parse_mode="Markdown")


def start_product_deletion(message):
    """Начинает процесс удаления товара"""
    products = load_json(PRODUCTS_FILE, [])

    if not products:
        bot.send_message(message.chat.id, "📦 Нет товаров для удаления.")
        return

    set_user_state(message.from_user.id, {
        'action': 'delete_product',
        'step': 'select'
    })

    response = "🗑️ *Удаление товара*\n\n"
    response += "Введите номер товара для удаления:\n\n"

    for i, product in enumerate(products, 1):
        response += f"{i}. {product['name']} - {product['price']:,} ₽\n"

    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row('❌ Отмена')

    bot.send_message(message.chat.id, response, parse_mode="Markdown", reply_markup=markup)


def handle_product_deletion(message, state):
    """Обрабатывает удаление товара"""
    user_id = message.from_user.id
    text = message.text.strip()

    try:
        product_num = int(text)
        products = load_json(PRODUCTS_FILE, [])

        if 1 <= product_num <= len(products):
            deleted_product = products.pop(product_num - 1)
            save_json(PRODUCTS_FILE, products)

            bot.send_message(
                user_id,
                f"✅ Товар *{deleted_product['name']}* успешно удален!",
                parse_mode="Markdown"
            )
            clear_user_state(user_id)
            send_welcome(message)
        else:
            bot.send_message(user_id, "❌ Неверный номер товара. Попробуйте снова:")
    except ValueError:
        bot.send_message(user_id, "❌ Введите номер товара:")


# --- ЗАПУСК БОТА ---

if __name__ == '__main__':
    print("🤖 Объединенный бот запущен...")
    print("📰 Управление новостями: ✅")
    print("🛒 Управление товарами: ✅")

    # Создаем необходимые файлы
    load_json(NEWS_FILE, [])
    load_json(PRODUCTS_FILE, [])
    load_json(AUTH_FILE, [])
    load_json(USER_STATES_FILE, {})

    # Создаем папку для изображений
    if not os.path.exists('images'):
        os.makedirs('images')
        print("📁 Папка images/ создана")

    print("\n✅ Все системы готовы!")
    print("🔑 Пароль по умолчанию: 12345")

    bot.infinity_polling()