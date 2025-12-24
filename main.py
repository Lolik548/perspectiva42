import subprocess
import threading
import sys


def run_flask():
    """Запускает Flask сервер"""
    subprocess.run([sys.executable, 'app.py'])


def run_unified_bot():
    """Запускает объединенный бот (новости + товары)"""
    subprocess.run([sys.executable, 'unified_bot.py'])


def run_requests_bot():
    """Запускает бота для заявок"""
    subprocess.run([sys.executable, 'requests_bot.py'])


if __name__ == '__main__':
    print("🚀 Запуск всех компонентов...")
    print("=" * 50)

    # Запускаем Flask
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    print("✅ Flask сервер запущен")

    # Запускаем объединенный бот
    unified_bot_thread = threading.Thread(target=run_unified_bot, daemon=True)
    unified_bot_thread.start()
    print("✅ Объединенный бот запущен (новости + товары)")

    # Запускаем бота для заявок
    requests_bot_thread = threading.Thread(target=run_requests_bot, daemon=True)
    requests_bot_thread.start()
    print("✅ Бот для заявок запущен")

    def run_reviews_bot():
        """Запускает бота для отзывов"""
        subprocess.run([sys.executable, 'reviews_bot.py'])


    # В основном блоке добавить:
    reviews_bot_thread = threading.Thread(target=run_reviews_bot, daemon=True)
    reviews_bot_thread.start()
    print("✅ Бот для отзывов запущен")

    print("\n" + "=" * 50)
    print("🎉 Все системы работают!")
    print("=" * 50)
    print("\n📋 Компоненты:")
    print("   🌐 Сайт: http://localhost:5000")
    print("   📱 Объединенный бот: управление новостями и товарами")
    print("   📬 Бот заявок: уведомления о новых заявках")
    print("\n🔑 Пароль для ботов: 12345")
    print("\n💡 Для остановки: Ctrl+C")
    print("=" * 50)

    try:
        flask_thread.join()
        unified_bot_thread.join()
        requests_bot_thread.join()
    except KeyboardInterrupt:
        print("\n\n👋 Остановка всех компонентов...")
        print("✅ Сервер остановлен")