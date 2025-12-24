import telebot
import json
import os
from datetime import datetime
import time

# --- КОНФИГУРАЦИЯ ---
BOT_TOKEN = '8435349926:AAGXITGcb_t-Pgk85iHLICKoJ2Js4fog9to'
ADMIN_CHAT_ID = '5957295856'
REQUESTS_FILE = 'requests.json'
LAST_CHECK_FILE = 'last_check.json'
COUNTER_FILE = 'request_counter.json'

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


def get_next_request_id():
    """Получает следующий ID заявки (начиная с 1)"""
    counter = load_json(COUNTER_FILE, {'last_id': 0})
    counter['last_id'] += 1
    save_json(COUNTER_FILE, counter)
    return counter['last_id']


def get_last_check_time():
    """Получает время последней проверки"""
    data = load_json(LAST_CHECK_FILE, {'last_check': 0})
    return data.get('last_check', 0)


def set_last_check_time():
    """Устанавливает текущее время как последнюю проверку"""
    save_json(LAST_CHECK_FILE, {'last_check': time.time()})


def get_request_by_id(request_id):
    """Получает заявку по ID"""
    requests_data = load_json(REQUESTS_FILE, [])
    for req in requests_data:
        if req['id'] == request_id:
            return req
    return None


def update_request_status(request_id, new_status, note=None):
    """Обновляет статус заявки"""
    requests_data = load_json(REQUESTS_FILE, [])

    for req in requests_data:
        if req['id'] == request_id:
            if new_status:
                req['status'] = new_status
            req['updated_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if note:
                if 'notes' not in req:
                    req['notes'] = []
                req['notes'].append({
                    'text': note,
                    'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

            save_json(REQUESTS_FILE, requests_data)
            return True

    return False


def delete_request(request_id):
    """Удаляет заявку по ID"""
    requests_data = load_json(REQUESTS_FILE, [])

    for i, req in enumerate(requests_data):
        if req['id'] == request_id:
            deleted = requests_data.pop(i)
            save_json(REQUESTS_FILE, requests_data)
            return deleted

    return None


def delete_by_status(status):
    """Удаляет все заявки с указанным статусом"""
    requests_data = load_json(REQUESTS_FILE, [])
    initial_count = len(requests_data)

    requests_data = [req for req in requests_data if req.get('status') != status]
    deleted_count = initial_count - len(requests_data)

    save_json(REQUESTS_FILE, requests_data)
    return deleted_count


def delete_old_requests():
    """Удаляет заявки старше 30 дней"""
    requests_data = load_json(REQUESTS_FILE, [])
    now = datetime.now()
    deleted_count = 0

    new_requests = []
    for req in requests_data:
        req_date = datetime.strptime(req['date'], "%Y-%m-%d %H:%M:%S")
        days_diff = (now - req_date).days

        if days_diff <= 30:
            new_requests.append(req)
        else:
            deleted_count += 1

    save_json(REQUESTS_FILE, new_requests)
    return deleted_count


def get_status_emoji(status):
    """Возвращает эмодзи для статуса"""
    statuses = {
        'new': '🆕',
        'in_progress': '⏳',
        'completed': '✅',
        'cancelled': '❌'
    }
    return statuses.get(status, '❓')


def get_status_text(status):
    """Возвращает текст для статуса"""
    statuses = {
        'new': 'Новая',
        'in_progress': 'В работе',
        'completed': 'Завершена',
        'cancelled': 'Отменена'
    }
    return statuses.get(status, 'Неизвестно')


# --- АВТОМАТИЧЕСКИЕ УВЕДОМЛЕНИЯ ---

def check_new_requests():
    """Проверяет новые заявки и отправляет уведомления"""
    last_check = get_last_check_time()
    requests_data = load_json(REQUESTS_FILE, [])

    new_requests = []
    for req in requests_data:
        req_date = datetime.strptime(req['date'], "%Y-%m-%d %H:%M:%S")
        req_timestamp = req_date.timestamp()

        if req_timestamp > last_check:
            new_requests.append(req)

    for req in reversed(new_requests):
        send_request_notification(req)

    if new_requests:
        set_last_check_time()


def send_request_notification(request_data):
    """Отправляет уведомление о новой заявке с кнопками управления"""
    status_emoji = get_status_emoji(request_data.get('status', 'new'))
    status_text = get_status_text(request_data.get('status', 'new'))

    message = f"🔔 *Новая заявка с сайта!*\n\n"
    message += f"👤 *Имя:* {request_data['name']}\n"
    message += f"📞 *Телефон:* `{request_data['phone']}`\n"

    if request_data.get('email'):
        message += f"📧 *Email:* {request_data['email']}\n"

    if request_data.get('message'):
        message += f"\n💬 *Сообщение:*\n{request_data['message']}\n"

    message += f"\n🕒 *Дата:* {request_data['date']}"
    message += f"\n🆔 *ID:* `{request_data['id']}`"
    message += f"\n📊 *Статус:* {status_emoji} {status_text}"

    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        telebot.types.InlineKeyboardButton("✅ Принять", callback_data=f"status_{request_data['id']}_in_progress"),
        telebot.types.InlineKeyboardButton("❌ Отклонить", callback_data=f"status_{request_data['id']}_cancelled")
    )
    markup.add(
        telebot.types.InlineKeyboardButton("ℹ️ Подробнее", callback_data=f"view_{request_data['id']}")
    )

    try:
        bot.send_message(ADMIN_CHAT_ID, message, parse_mode='Markdown', reply_markup=markup)
        print(f"✅ Уведомление отправлено о заявке #{request_data['id']}")
    except Exception as e:
        print(f"❌ Ошибка отправки уведомления: {e}")


# --- ГЛАВНОЕ МЕНЮ ---

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add('📋 Работа с заявками', '📊 Статистика и др.')

    bot.send_message(
        message.chat.id,
        "👋 *CRM Система управления заявками*\n\n"
        "Выберите раздел:\n\n"
        "📋 *Работа с заявками*\n"
        "   Просмотр, управление статусами\n\n"
        "📊 *Статистика и др.*\n"
        "   Аналитика, удаление, поиск",
        parse_mode='Markdown',
        reply_markup=markup
    )


# --- МЕНЮ "РАБОТА С ЗАЯВКАМИ" ---

@bot.message_handler(func=lambda message: message.text == '📋 Работа с заявками')
def show_requests_menu(message):
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add('📋 Все заявки', '🆕 Новые')
    markup.add('⏳ В работе', '✅ Завершено')
    markup.add('❌ Отменено', '« Назад')

    bot.send_message(
        message.chat.id,
        "📋 *Работа с заявками*\n\n"
        "Выберите категорию:",
        parse_mode='Markdown',
        reply_markup=markup
    )


# --- МЕНЮ "СТАТИСТИКА И ДР." ---

@bot.message_handler(func=lambda message: message.text == '📊 Статистика и др.')
def show_stats_menu(message):
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add('📊 Статистика', '🔍 Поиск по ID')
    markup.add('🗑️ Удалить', '🔄 Обновить')
    markup.add('« Назад')

    bot.send_message(
        message.chat.id,
        "📊 *Статистика и дополнительно*\n\n"
        "Выберите действие:",
        parse_mode='Markdown',
        reply_markup=markup
    )


# --- ОБРАБОТЧИК КНОПКИ "НАЗАД" ---

@bot.message_handler(func=lambda message: message.text == '« Назад')
def go_back(message):
    send_welcome(message)


# --- ПРОСМОТР ВСЕХ ЗАЯВОК ---

@bot.message_handler(func=lambda message: message.text == '📋 Все заявки')
def show_all_requests(message):
    requests_data = load_json(REQUESTS_FILE, [])

    if not requests_data:
        bot.send_message(message.chat.id, "📭 Заявок пока нет.")
        return

    # Сортируем по ID
    requests_data.sort(key=lambda x: x['id'], reverse=True)

    stats = {'new': 0, 'in_progress': 0, 'completed': 0, 'cancelled': 0}
    for req in requests_data:
        status = req.get('status', 'new')
        stats[status] = stats.get(status, 0) + 1

    response = f"📋 *Все заявки ({len(requests_data)})*\n\n"
    response += f"🆕 Новые: {stats['new']} | "
    response += f"⏳ В работе: {stats['in_progress']}\n"
    response += f"✅ Завершено: {stats['completed']} | "
    response += f"❌ Отменено: {stats['cancelled']}\n\n"
    response += f"─────────────\n\n"

    for i, req in enumerate(requests_data[:15], 1):
        status_emoji = get_status_emoji(req.get('status', 'new'))
        response += f"{status_emoji} ID: *{req['id']}* - {req['name']}\n"
        response += f"   📞 {req['phone']}\n\n"

    if len(requests_data) > 15:
        response += f"_...и еще {len(requests_data) - 15} заявок_\n\n"

    response += "💡 *Введите ID заявки для просмотра*"

    bot.send_message(message.chat.id, response, parse_mode='Markdown')


# --- НОВЫЕ ЗАЯВКИ ---

@bot.message_handler(func=lambda message: message.text == '🆕 Новые')
def show_new_requests(message):
    requests_data = load_json(REQUESTS_FILE, [])
    new_requests = [req for req in requests_data if req.get('status') == 'new']
    new_requests.sort(key=lambda x: x['id'], reverse=True)

    if not new_requests:
        bot.send_message(message.chat.id, "📭 Новых заявок нет.")
        return

    response = f"🆕 *Новые заявки ({len(new_requests)})*\n\n"

    for req in new_requests[:10]:
        response += f"🆔 *{req['id']}* - {req['name']}\n"
        response += f"📞 {req['phone']}\n"
        response += f"📅 {req['date']}\n\n"

    if len(new_requests) > 10:
        response += f"_...и еще {len(new_requests) - 10} новых_\n\n"

    response += "💡 *Введите ID для просмотра*"

    bot.send_message(message.chat.id, response, parse_mode='Markdown')


# --- В РАБОТЕ ---

@bot.message_handler(func=lambda message: message.text == '⏳ В работе')
def show_in_progress(message):
    requests_data = load_json(REQUESTS_FILE, [])
    in_progress = [req for req in requests_data if req.get('status') == 'in_progress']
    in_progress.sort(key=lambda x: x['id'], reverse=True)

    if not in_progress:
        bot.send_message(message.chat.id, "📭 Заявок в работе нет.")
        return

    response = f"⏳ *В работе ({len(in_progress)})*\n\n"

    for req in in_progress[:10]:
        response += f"🆔 *{req['id']}* - {req['name']}\n"
        response += f"📞 {req['phone']}\n"
        if req.get('updated_at'):
            response += f"🔄 {req['updated_at']}\n"
        response += "\n"

    if len(in_progress) > 10:
        response += f"_...и еще {len(in_progress) - 10}_\n\n"

    response += "💡 *Введите ID для управления*"

    bot.send_message(message.chat.id, response, parse_mode='Markdown')


# --- ЗАВЕРШЕНО ---

@bot.message_handler(func=lambda message: message.text == '✅ Завершено')
def show_completed(message):
    requests_data = load_json(REQUESTS_FILE, [])
    completed = [req for req in requests_data if req.get('status') == 'completed']
    completed.sort(key=lambda x: x['id'], reverse=True)

    if not completed:
        bot.send_message(message.chat.id, "📭 Завершенных заявок нет.")
        return

    response = f"✅ *Завершено ({len(completed)})*\n\n"

    for req in completed[:10]:
        response += f"🆔 *{req['id']}* - {req['name']}\n"
        response += f"📞 {req['phone']}\n"
        if req.get('updated_at'):
            response += f"✅ {req['updated_at']}\n"
        response += "\n"

    if len(completed) > 10:
        response += f"_...и еще {len(completed) - 10}_"

    bot.send_message(message.chat.id, response, parse_mode='Markdown')


# --- ОТМЕНЕНО ---

@bot.message_handler(func=lambda message: message.text == '❌ Отменено')
def show_cancelled(message):
    requests_data = load_json(REQUESTS_FILE, [])
    cancelled = [req for req in requests_data if req.get('status') == 'cancelled']
    cancelled.sort(key=lambda x: x['id'], reverse=True)

    if not cancelled:
        bot.send_message(message.chat.id, "📭 Отмененных заявок нет.")
        return

    response = f"❌ *Отменено ({len(cancelled)})*\n\n"

    for req in cancelled[:10]:
        response += f"🆔 *{req['id']}* - {req['name']}\n"
        response += f"📞 {req['phone']}\n"
        response += f"📅 {req['date']}\n\n"

    if len(cancelled) > 10:
        response += f"_...и еще {len(cancelled) - 10}_"

    bot.send_message(message.chat.id, response, parse_mode='Markdown')


# --- СТАТИСТИКА ---

@bot.message_handler(func=lambda message: message.text == '📊 Статистика')
def show_stats(message):
    requests_data = load_json(REQUESTS_FILE, [])

    if not requests_data:
        bot.send_message(message.chat.id, "📭 Статистика недоступна - нет заявок.")
        return

    stats = {'new': 0, 'in_progress': 0, 'completed': 0, 'cancelled': 0}
    for req in requests_data:
        status = req.get('status', 'new')
        stats[status] = stats.get(status, 0) + 1

    total = len(requests_data)
    today_count = 0
    week_count = 0
    month_count = 0

    now = datetime.now()
    for req in requests_data:
        req_date = datetime.strptime(req['date'], "%Y-%m-%d %H:%M:%S")
        days_diff = (now - req_date).days

        if days_diff == 0:
            today_count += 1
        if days_diff <= 7:
            week_count += 1
        if days_diff <= 30:
            month_count += 1

    response = f"📊 *Статистика заявок*\n\n"
    response += f"📈 *Всего:* {total}\n\n"

    response += f"*По статусам:*\n"
    response += f"🆕 Новые: {stats['new']}\n"
    response += f"⏳ В работе: {stats['in_progress']}\n"
    response += f"✅ Завершены: {stats['completed']}\n"
    response += f"❌ Отменены: {stats['cancelled']}\n\n"

    response += f"*По периодам:*\n"
    response += f"📅 Сегодня: {today_count}\n"
    response += f"📆 За неделю: {week_count}\n"
    response += f"📊 За месяц: {month_count}\n\n"

    if total > 0:
        completed_rate = (stats['completed'] / total) * 100
        response += f"📈 *Конверсия:* {completed_rate:.1f}%"

    bot.send_message(message.chat.id, response, parse_mode='Markdown')


# --- ПОИСК ---

@bot.message_handler(func=lambda message: message.text == '🔍 Поиск по ID')
def search_prompt(message):
    bot.send_message(
        message.chat.id,
        "🔍 *Поиск заявки*\n\nВведите ID заявки:",
        parse_mode='Markdown'
    )


# --- УДАЛЕНИЕ ---

@bot.message_handler(func=lambda message: message.text == '🗑️ Удалить')
def show_delete_menu(message):
    requests_data = load_json(REQUESTS_FILE, [])

    if not requests_data:
        bot.send_message(message.chat.id, "📭 Нет заявок для удаления.")
        return

    response = "🗑️ *Удаление заявок*\n\nВыберите способ:"

    markup = telebot.types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        telebot.types.InlineKeyboardButton("🗑️ По ID", callback_data="delete_by_id"),
        telebot.types.InlineKeyboardButton("❌ Все отмененные", callback_data="delete_cancelled"),
        telebot.types.InlineKeyboardButton("✅ Все завершенные", callback_data="delete_completed"),
        telebot.types.InlineKeyboardButton("🧹 Старые (30+ дней)", callback_data="delete_old"),
        telebot.types.InlineKeyboardButton("⚠️ Удалить ВСЕ", callback_data="delete_all_confirm")
    )

    bot.send_message(message.chat.id, response, parse_mode='Markdown', reply_markup=markup)


# --- ОБНОВИТЬ ---

@bot.message_handler(func=lambda message: message.text == '🔄 Обновить')
def refresh_data(message):
    bot.send_message(message.chat.id, "🔄 Данные обновлены!")
    show_all_requests(message)


# --- ДЕТАЛЬНЫЙ ПРОСМОТР ЗАЯВКИ ---

def send_detailed_request(chat_id, req):
    """Отправляет подробную информацию о заявке"""
    status_emoji = get_status_emoji(req.get('status', 'new'))
    status_text = get_status_text(req.get('status', 'new'))

    message = f"📋 *Заявка #{req['id']}*\n\n"
    message += f"👤 *Клиент:* {req['name']}\n"
    message += f"📞 *Телефон:* `{req['phone']}`\n"

    if req.get('email'):
        message += f"📧 *Email:* {req['email']}\n"

    message += f"\n🕒 *Создана:* {req['date']}\n"

    if req.get('updated_at'):
        message += f"🔄 *Обновлена:* {req['updated_at']}\n"

    message += f"\n📊 *Статус:* {status_emoji} {status_text}\n"

    if req.get('message'):
        message += f"\n💬 *Сообщение:*\n{req['message']}\n"

    if req.get('notes'):
        message += f"\n📝 *Заметки:*\n"
        for note in req['notes'][-3:]:
            message += f"• {note['date']}: {note['text']}\n"

    markup = telebot.types.InlineKeyboardMarkup(row_width=2)

    current_status = req.get('status', 'new')

    if current_status == 'new':
        markup.add(
            telebot.types.InlineKeyboardButton("✅ Принять", callback_data=f"status_{req['id']}_in_progress"),
            telebot.types.InlineKeyboardButton("❌ Отклонить", callback_data=f"status_{req['id']}_cancelled")
        )
    elif current_status == 'in_progress':
        markup.add(
            telebot.types.InlineKeyboardButton("✅ Завершить", callback_data=f"status_{req['id']}_completed"),
            telebot.types.InlineKeyboardButton("❌ Отменить", callback_data=f"status_{req['id']}_cancelled")
        )
    elif current_status == 'completed':
        markup.add(
            telebot.types.InlineKeyboardButton("🔄 Вернуть в работу", callback_data=f"status_{req['id']}_in_progress")
        )
    elif current_status == 'cancelled':
        markup.add(
            telebot.types.InlineKeyboardButton("🔄 Вернуть в работу", callback_data=f"status_{req['id']}_in_progress")
        )

    markup.add(
        telebot.types.InlineKeyboardButton("📝 Заметка", callback_data=f"note_{req['id']}"),
        telebot.types.InlineKeyboardButton("🔄 Обновить", callback_data=f"view_{req['id']}")
    )
    markup.add(
        telebot.types.InlineKeyboardButton("🗑️ Удалить", callback_data=f"delete_confirm_{req['id']}")
    )

    bot.send_message(chat_id, message, parse_mode='Markdown', reply_markup=markup)


# --- ОБРАБОТЧИК ЧИСЛОВЫХ СООБЩЕНИЙ (ID) ---

@bot.message_handler(func=lambda message: message.text.isdigit())
def handle_id_input(message):
    request_id = int(message.text)
    req = get_request_by_id(request_id)

    if req:
        send_detailed_request(message.chat.id, req)
    else:
        bot.send_message(
            message.chat.id,
            f"❌ Заявка #{request_id} не найдена\n\n💡 Проверьте правильность ID"
        )


# --- ОБРАБОТЧИК CALLBACK КНОПОК ---

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    data = call.data

    if data.startswith('status_'):
        parts = data.split('_')
        request_id = int(parts[1])
        # Собираем остаток строки обратно, чтобы получить "in_progress"
        new_status = "_".join(parts[2:])

        if update_request_status(request_id, new_status):
            status_text = get_status_text(new_status)
            status_emoji = get_status_emoji(new_status)
            bot.answer_callback_query(call.id, f"{status_emoji} {status_text}")

            req = get_request_by_id(request_id)
            if req:
                try:
                    # Пытаемся редактировать старое сообщение вместо удаления/отправки нового
                    # чтобы не спамить в чате
                    bot.delete_message(call.message.chat.id, call.message.message_id)
                except:
                    pass
                send_detailed_request(call.message.chat.id, req)
        else:
            bot.answer_callback_query(call.id, "❌ Ошибка")

    elif data.startswith('view_'):
        request_id = int(data.split('_')[1])
        req = get_request_by_id(request_id)

        if req:
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            send_detailed_request(call.message.chat.id, req)
            bot.answer_callback_query(call.id)
        else:
            bot.answer_callback_query(call.id, "❌ Не найдена")

    elif data.startswith('note_'):
        request_id = int(data.split('_')[1])
        bot.answer_callback_query(call.id, "📝 Введите заметку...")

        msg = bot.send_message(
            call.message.chat.id,
            f"📝 *Заметка к заявке #{request_id}*\n\nВведите текст:",
            parse_mode='Markdown'
        )
        bot.register_next_step_handler(msg, lambda m: add_note(m, request_id))

    elif data == 'delete_by_id':
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "🗑️ *Удаление по ID*\n\nВведите ID:",
            parse_mode='Markdown'
        )
        bot.register_next_step_handler(msg, process_delete_by_id)

    elif data == 'delete_cancelled':
        bot.answer_callback_query(call.id, "⏳ Удаление...")
        deleted = delete_by_status('cancelled')
        bot.send_message(call.message.chat.id, f"✅ Удалено: {deleted}")

    elif data == 'delete_completed':
        bot.answer_callback_query(call.id, "⏳ Удаление...")
        deleted = delete_by_status('completed')
        bot.send_message(call.message.chat.id, f"✅ Удалено: {deleted}")

    elif data == 'delete_old':
        bot.answer_callback_query(call.id, "⏳ Удаление...")
        deleted = delete_old_requests()
        bot.send_message(call.message.chat.id, f"✅ Удалено старых: {deleted}")

    elif data == 'delete_all_confirm':
        bot.answer_callback_query(call.id, "⚠️ Подтвердите!")
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(
            telebot.types.InlineKeyboardButton("⚠️ ДА, удалить ВСЕ", callback_data="delete_all_yes"),
            telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_delete")
        )
        bot.send_message(
            call.message.chat.id,
            "⚠️ *ВНИМАНИЕ!*\n\nУдалить *ВСЕ* заявки?\n\n*Необратимо!*",
            parse_mode='Markdown',
            reply_markup=markup
        )

    elif data == 'delete_all_yes':
        bot.answer_callback_query(call.id, "🗑️ Удаление...")
        requests_data = load_json(REQUESTS_FILE, [])
        count = len(requests_data)
        save_json(REQUESTS_FILE, [])
        bot.send_message(call.message.chat.id, f"✅ Удалено: {count}")

    elif data.startswith('delete_confirm_'):
        request_id = int(data.split('_')[2])
        req = get_request_by_id(request_id)

        if req:
            bot.answer_callback_query(call.id, "⚠️ Подтвердите")
            markup = telebot.types.InlineKeyboardMarkup()
            markup.add(
                telebot.types.InlineKeyboardButton("✅ Удалить", callback_data=f"delete_yes_{request_id}"),
                telebot.types.InlineKeyboardButton("❌ Отмена", callback_data=f"view_{request_id}")
            )
            bot.send_message(
                call.message.chat.id,
                f"⚠️ Удалить заявку #{request_id}?\n\n👤 {req['name']}\n📞 {req['phone']}",
                reply_markup=markup
            )

    elif data.startswith('delete_yes_'):
        request_id = int(data.split('_')[2])
        deleted = delete_request(request_id)

        if deleted:
            bot.answer_callback_query(call.id, "✅ Удалена")
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            bot.send_message(
                call.message.chat.id,
                f"✅ *Удалена*\n\n🆔 {request_id}\n👤 {deleted['name']}",
                parse_mode='Markdown'
            )

    elif data == 'cancel_delete':
        bot.answer_callback_query(call.id, "❌ Отменено")
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass


def add_note(message, request_id):
    """Добавляет заметку к заявке"""
    note_text = message.text

    if update_request_status(request_id, None, note=note_text):
        bot.send_message(message.chat.id, f"✅ Заметка добавлена")

        req = get_request_by_id(request_id)
        if req:
            send_detailed_request(message.chat.id, req)
    else:
        bot.send_message(message.chat.id, "❌ Ошибка")


def process_delete_by_id(message):
    """Обрабатывает удаление заявки по ID"""
    try:
        request_id = int(message.text)
        req = get_request_by_id(request_id)

        if req:
            markup = telebot.types.InlineKeyboardMarkup()
            markup.add(
                telebot.types.InlineKeyboardButton("✅ Удалить", callback_data=f"delete_yes_{request_id}"),
                telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_delete")
            )
            bot.send_message(
                message.chat.id,
                f"⚠️ Удалить #{request_id}?\n\n👤 {req['name']}\n📞 {req['phone']}",
                reply_markup=markup
            )
        else:
            bot.send_message(message.chat.id, f"❌ Заявка #{request_id} не найдена")
    except ValueError:
        bot.send_message(message.chat.id, "❌ Неверный формат")


# --- ЗАПУСК БОТА ---

if __name__ == '__main__':
    print("🤖 CRM Бот запущен...")
    print(f"📱 Админ: {ADMIN_CHAT_ID}")
    print("✨ Функции:")
    print("   ✅ Нумерация ID с 1")
    print("   ✅ 2 главных меню")
    print("   ✅ Работа с заявками по ID")
    print("   ✅ Заметки + статусы")
    print("   ✅ Кнопка завершения")

    load_json(REQUESTS_FILE, [])
    load_json(LAST_CHECK_FILE, {'last_check': time.time()})
    load_json(COUNTER_FILE, {'last_id': 0})


    def check_requests_loop():
        while True:
            try:
                check_new_requests()
                time.sleep(30)
            except Exception as e:
                print(f"❌ Ошибка: {e}")
                time.sleep(60)


    import threading

    check_thread = threading.Thread(target=check_requests_loop, daemon=True)
    check_thread.start()

    bot.infinity_polling()