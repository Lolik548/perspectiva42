import telebot
import json
import os
from datetime import datetime
from telebot import types

# --- КОНФИГУРАЦИЯ ---
BOT_TOKEN = '8456919675:AAGC9tySxBHB1Z17hE_4CBV4un6Qmka1UqQ'
REVIEWS_FILE = 'reviews.json'
USER_REVIEWS_FILE = 'user_reviews.json'
USER_STATES_FILE = 'user_states.json'

bot = telebot.TeleBot(BOT_TOKEN)


# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---

def load_json(filename, default_data):
    """Загружает данные из JSON"""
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
    """Сохраняет данные в JSON"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def has_user_reviewed(user_id):
    """Проверяет, оставлял ли пользователь отзыв"""
    user_reviews = load_json(USER_REVIEWS_FILE, [])
    return user_id in user_reviews


def mark_user_reviewed(user_id):
    """Отмечает, что пользователь оставил отзыв"""
    user_reviews = load_json(USER_REVIEWS_FILE, [])
    if user_id not in user_reviews:
        user_reviews.append(user_id)
        save_json(USER_REVIEWS_FILE, user_reviews)


def get_user_state(user_id):
    """Получает состояние пользователя"""
    states = load_json(USER_STATES_FILE, {})
    return states.get(str(user_id))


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


def save_review(user_id, username, rating, review_text):
    """Сохраняет отзыв в базу данных"""
    reviews = load_json(REVIEWS_FILE, [])

    new_review = {
        'id': len(reviews) + 1,
        'user_id': user_id,
        'username': username or 'Анонимный пользователь',
        'rating': rating,
        'text': review_text,
        'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    reviews.insert(0, new_review)
    save_json(REVIEWS_FILE, reviews)
    return new_review


# --- КОМАНДЫ БОТА ---

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    """Приветственное сообщение"""
    user_id = message.from_user.id

    if has_user_reviewed(user_id):
        bot.send_message(
            message.chat.id,
            "✅ *Спасибо!*\n\n"
            "Вы уже оставили свой отзыв о компании «Перспектива ТЦ».\n\n"
            "Один пользователь может оставить только один отзыв.",
            parse_mode='Markdown'
        )
    else:
        show_rating_buttons(message.chat.id)


def show_rating_buttons(chat_id):
    """Показывает кнопки с оценкой"""
    markup = types.InlineKeyboardMarkup(row_width=5)

    buttons = [
        types.InlineKeyboardButton("1⭐", callback_data="rating_1"),
        types.InlineKeyboardButton("2⭐", callback_data="rating_2"),
        types.InlineKeyboardButton("3⭐", callback_data="rating_3"),
        types.InlineKeyboardButton("4⭐", callback_data="rating_4"),
        types.InlineKeyboardButton("5⭐", callback_data="rating_5")
    ]

    markup.add(*buttons)

    bot.send_message(
        chat_id,
        "⭐ *Оцените компанию «Перспектива ТЦ»*\n\n"
        "Выберите количество звезд:",
        parse_mode='Markdown',
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith('rating_'))
def handle_rating(call):
    """Обработка выбора рейтинга"""
    user_id = call.from_user.id
    rating = int(call.data.split('_')[1])

    # Сохраняем рейтинг в состояние
    set_user_state(user_id, {
        'rating': rating,
        'step': 'waiting_review'
    })

    stars = '⭐' * rating
    bot.edit_message_text(
        f"✅ Вы поставили оценку: {stars}\n\n"
        f"📝 Теперь напишите свой отзыв (до 500 символов):",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode='Markdown'
    )

    bot.answer_callback_query(call.id, f"Выбрано: {rating} звезд")


@bot.message_handler(func=lambda message: True)
def handle_review_text(message):
    """Обработка текста отзыва"""
    user_id = message.from_user.id
    username = message.from_user.first_name
    review_text = message.text.strip()

    # Проверка, оставлял ли пользователь отзыв
    if has_user_reviewed(user_id):
        bot.send_message(
            message.chat.id,
            "⚠️ *Вы уже оставили отзыв*\n\n"
            "Один пользователь может оставить только один отзыв о нашей компании.\n\n"
            "Спасибо за ваше мнение! 🙏",
            parse_mode='Markdown'
        )
        return

    # Получаем состояние пользователя
    state = get_user_state(user_id)

    if not state or state.get('step') != 'waiting_review':
        bot.send_message(
            message.chat.id,
            "⚠️ Сначала выберите оценку.\n\n"
            "Используйте команду /start"
        )
        return

    rating = state.get('rating')

    # Проверка длины отзыва
    if len(review_text) > 500:
        bot.send_message(
            message.chat.id,
            "❌ *Отзыв слишком длинный*\n\n"
            f"Ваш отзыв содержит {len(review_text)} символов.\n"
            "Максимальная длина: 500 символов.\n\n"
            "Пожалуйста, сократите текст и отправьте снова:",
            parse_mode='Markdown'
        )
        return

    # Проверка минимальной длины
    if len(review_text) < 10:
        bot.send_message(
            message.chat.id,
            "⚠️ *Отзыв слишком короткий*\n\n"
            "Пожалуйста, напишите более подробный отзыв (минимум 10 символов):",
            parse_mode='Markdown'
        )
        return

    # Сохранение отзыва
    review = save_review(user_id, username, rating, review_text)
    mark_user_reviewed(user_id)
    clear_user_state(user_id)

    stars = '⭐' * rating

    bot.send_message(
        message.chat.id,
        "✅ *Отзыв успешно опубликован!*\n\n"
        "Спасибо за ваше мнение! Ваш отзыв поможет нам стать лучше.\n\n"
        f"⭐ *Ваша оценка:* {stars}\n"
        f"📝 *Ваш отзыв:*\n_{review_text}_\n\n"
        f"📅 Дата публикации: {review['date']}\n"
        f"🆔 ID отзыва: #{review['id']}",
        parse_mode='Markdown'
    )

    print(f"✅ Новый отзыв от {username} (ID: {user_id}): {rating} звезд, {review_text[:50]}...")


# --- ЗАПУСК БОТА ---

if __name__ == '__main__':
    print("📝 Бот для приема отзывов запущен...")
    print("🔗 Ссылка на бота: https://t.me/YourBotUsername")

    # Создаем файлы если их нет
    load_json(REVIEWS_FILE, [])
    load_json(USER_REVIEWS_FILE, [])
    load_json(USER_STATES_FILE, {})

    print("✅ Система готова к приему отзывов!")
    print("📊 Функции:")
    print("   • Выбор рейтинга (1-5 звезд)")
    print("   • Прием отзывов до 500 символов")
    print("   • Один отзыв на пользователя")
    print("   • Сохранение по user_id")

    bot.infinity_polling()