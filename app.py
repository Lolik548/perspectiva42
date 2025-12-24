from flask import Flask, jsonify, send_from_directory, request, redirect
from flask_cors import CORS
import json
import os
import re
import requests
from datetime import datetime

app = Flask(__name__, static_folder='.')
CORS(app)

# Константы файлов
NEWS_FILE = 'news.json'
REQUESTS_FILE = 'requests.json'
PRODUCTS_FILE = 'products.json'
METRICS_FILE = 'metrics.json'
REVIEWS_FILE = 'reviews.json'


# === МЕТРИКИ (Без изменений) ===

def load_metrics():
    if os.path.exists(METRICS_FILE):
        try:
            with open(METRICS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {
        'page_views': {},
        'article_views': {},
        'product_views': {},
        'total_visits': 0,
        'form_submissions': 0,
        'calculator_uses': 0
    }


def save_metrics(metrics):
    with open(METRICS_FILE, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=4)


def increment_metric(metric_type, key=None):
    metrics = load_metrics()
    if key:
        if metric_type not in metrics:
            metrics[metric_type] = {}
        metrics[metric_type][str(key)] = metrics[metric_type].get(str(key), 0) + 1
    else:
        metrics[metric_type] = metrics.get(metric_type, 0) + 1
    save_metrics(metrics)
    return metrics


# === ЧПУ И РОУТИНГ СТРАНИЦ ===

@app.route('/')
def index():
    """Главная страница"""
    increment_metric('page_views', 'index')
    increment_metric('total_visits')
    return send_from_directory('.', 'index.html')


@app.route('/<path:path>')
def serve_any_file(path):
    """
    Универсальный обработчик ЧПУ и статики.
    1. Если путь заканчивается на .html -> редирект на ЧПУ версию.
    2. Если это известная страница (без .html) -> отдаем её.
    3. Иначе -> отдаем как обычный файл (картинки, стили).
    """
    # Список существующих HTML страниц вашего сайта
    valid_pages = ['products', 'about-detailed']

    # 1. Убираем .html из URL для ЧПУ (редирект для SEO)
    if path.endswith('.html'):
        new_path = path.replace('.html', '')
        return redirect(f'/{new_path}', code=301)

    # 2. Если это запрос к странице из списка valid_pages
    if path in valid_pages:
        increment_metric('page_views', path)
        return send_from_directory('.', f'{path}.html')

    # 3. Раздача статических файлов (css, js, изображения)
    return send_from_directory('.', path)


# === API МЕТРИКИ ===

@app.route('/api/metrics/track', methods=['POST'])
def track_metric():
    try:
        data = request.get_json()
        metric_type = data.get('type')
        key = data.get('key')
        if not metric_type:
            return jsonify({'error': 'Тип метрики обязателен'}), 400
        increment_metric(metric_type, key)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': 'Ошибка сервера'}), 500


@app.route('/api/metrics/stats', methods=['GET'])
def get_stats():
    try:
        metrics = load_metrics()
        stats = {
            'total_visits': metrics.get('total_visits', 0),
            'form_submissions': metrics.get('form_submissions', 0),
            'calculator_uses': metrics.get('calculator_uses', 0),
            'popular_articles': sorted(metrics.get('article_views', {}).items(), key=lambda x: x[1], reverse=True)[:5],
            'popular_products': sorted(metrics.get('product_views', {}).items(), key=lambda x: x[1], reverse=True)[:5],
            'page_views': metrics.get('page_views', {})
        }
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': 'Ошибка сервера'}), 500


# === API КОНТЕНТ (Товары, Новости, Отзывы) ===

@app.route('/api/news', methods=['GET'])
def get_news():
    if os.path.exists(NEWS_FILE):
        with open(NEWS_FILE, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))
    return jsonify([])


@app.route('/api/article/<int:article_id>', methods=['GET'])
def get_article(article_id):
    increment_metric('article_views', article_id)
    if os.path.exists(NEWS_FILE):
        with open(NEWS_FILE, 'r', encoding='utf-8') as f:
            news = json.load(f)
            article = next((a for a in news if a.get('id') == article_id), None)
            if article: return jsonify(article)
    return jsonify({'error': 'Статья не найдена'}), 404


@app.route('/api/products', methods=['GET'])
def get_products():
    if os.path.exists(PRODUCTS_FILE):
        with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))
    return jsonify([])


@app.route('/api/reviews', methods=['GET'])
def get_reviews():
    if os.path.exists(REVIEWS_FILE):
        with open(REVIEWS_FILE, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))
    return jsonify([])


# === API ЗАЯВКИ И КАПЧА ===

@app.route('/api/submit-request', methods=['POST'])
def submit_request():
    try:
        data = request.get_json()
        if not data.get('name') or not data.get('phone'):
            return jsonify({'error': 'Имя и телефон обязательны'}), 400

        captcha_token = data.get('captchaToken')
        if not captcha_token:
            return jsonify({'error': 'Пройдите проверку капчи'}), 400

        # Валидация капчи в Яндекс
        captcha_res = requests.post(
            'https://smartcaptcha.yandexcloud.net/validate',
            data={
                'secret': 'ysc2_8S0tnMVs52PxSGFcy5w4Ef2yzD7Dx7pfLIE5e7sNd48a1239',
                'token': captcha_token,
                'ip': request.remote_addr
            },
            timeout=10
        ).json()

        if captcha_res.get('status') != 'ok':
            return jsonify({'error': 'Капча не пройдена'}), 400

        increment_metric('form_submissions')

        # Логика сохранения заявки
        requests_data = []
        if os.path.exists(REQUESTS_FILE):
            with open(REQUESTS_FILE, 'r', encoding='utf-8') as f:
                requests_data = json.load(f)

        new_id = len(requests_data) + 1
        new_request = {
            'id': new_id,
            'name': data['name'],
            'phone': data['phone'],
            'email': data.get('email', ''),
            'message': data.get('message', ''),
            'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'status': 'new'
        }
        requests_data.insert(0, new_request)

        with open(REQUESTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(requests_data, f, ensure_ascii=False, indent=4)

        return jsonify({'success': True, 'id': new_id})
    except Exception as e:
        return jsonify({'error': 'Ошибка сервера'}), 500


@app.route('/api/check-status', methods=['POST'])
def check_status():
    try:
        data = request.get_json()
        phone = re.sub(r'[^\d]', '', data.get('phone', ''))
        email = data.get('email', '').strip().lower()

        if os.path.exists(REQUESTS_FILE):
            with open(REQUESTS_FILE, 'r', encoding='utf-8') as f:
                all_reqs = json.load(f)
                match = [
                    {'id': r['id'], 'date': r['date'], 'status': r['status']}
                    for r in all_reqs
                    if re.sub(r'[^\d]', '', r.get('phone', '')) == phone and r.get('email', '').lower() == email
                ]
                return jsonify({'requests': match})
    except:
        pass
    return jsonify({'requests': []})


if __name__ == '__main__':
    # Инициализация файлов (Без изменений)
    for file in [NEWS_FILE, REQUESTS_FILE, PRODUCTS_FILE, METRICS_FILE, REVIEWS_FILE]:
        if not os.path.exists(file):
            with open(file, 'w', encoding='utf-8') as f:
                json.dump({} if file == METRICS_FILE else [], f)

    app.run(host='0.0.0.0', port=5000)