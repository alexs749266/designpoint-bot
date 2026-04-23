import telebot
import requests
import base64
import json
import os

BOT_TOKEN = os.environ.get('BOT_TOKEN')
GITHUB_TOKEN = os.environ.get('GITHUB_TOKEN')
GITHUB_REPO = 'alexs749266/designpoint-website'
ADMIN_IDS = [1064912060]  # заполним после первого запуска

bot = telebot.TeleBot(BOT_TOKEN)

user_state = {}

SECTIONS = {
    '🛋 Гостиная': 'living',
    '🛏 Спальня': 'bedroom',
    '🌿 Уличная': 'outdoor',
    '🧵 Текстиль': 'textile',
    '💡 Освещение': 'lighting',
    '🎨 Декор': 'decor',
    '🛁 Ванная': 'bath',
    '🪵 Корпусная': 'cabinet',
    '🪟 Отделка': 'finishing'
}

SUBSECTIONS = {
    'living': ['Диваны','Кресла','Столы обеденные','Столы журнальные','Стулья','Барные стулья','TV тумбы','Буфеты','Консоли'],
    'bedroom': ['Кровати','Тумбы прикроватные','Диваны','Кресла','Пуфики','Комоды','Сейфы'],
    'outdoor': ['Качели','Диваны','Кресла','Лежаки','Столы','Стулья','Зонты'],
    'textile': ['Шторы','Покрывала и подушки','Ковры'],
    'lighting': ['Люстры','Бра','Настольные лампы','Уличные светильники','Освещение для ванны'],
    'decor': ['Картины / ART','Посуда','Винтаж'],
    'bath': ['Раковины','Ванны','Смесители'],
    'cabinet': ['Кухни','Шкафы','Гардеробные'],
    'finishing': ['Обои декоративные','Стеклоблоки','Декоративные панели','Декоративная плитка']
}

def get_file(path):
    url = f'https://api.github.com/repos/{GITHUB_REPO}/contents/{path}'
    r = requests.get(url, headers={'Authorization': f'token {GITHUB_TOKEN}'})
    if r.status_code == 200:
        data = r.json()
        content = base64.b64decode(data['content']).decode('utf-8')
        return content, data['sha']
    return None, None

def update_file(path, content, sha, message):
    url = f'https://api.github.com/repos/{GITHUB_REPO}/contents/{path}'
    data = {
        'message': message,
        'content': base64.b64encode(content.encode('utf-8')).decode('utf-8'),
        'sha': sha
    }
    r = requests.put(url, json=data, headers={'Authorization': f'token {GITHUB_TOKEN}'})
    return r.status_code == 200

def upload_image(photo_bytes, filename):
    url = f'https://api.github.com/repos/{GITHUB_REPO}/contents/assets/images/{filename}'
    r = requests.get(url, headers={'Authorization': f'token {GITHUB_TOKEN}'})
    sha = r.json().get('sha') if r.status_code == 200 else None
    data = {
        'message': f'Add image {filename}',
        'content': base64.b64encode(photo_bytes).decode('utf-8')
    }
    if sha:
        data['sha'] = sha
    r = requests.put(url, json=data, headers={'Authorization': f'token {GITHUB_TOKEN}'})
    if r.status_code in [200, 201]:
        return f'https://designpoint.studio/assets/images/{filename}'
    return None

def add_card_to_html(section, subsection, name, description, price, sale, is_new, photo_url):
    content, sha = get_file('shop.html')
    if not content:
        return False

    badge = ''
    if is_new:
        badge = '<span class="product-badge badge-new">New 2026</span>'
    elif sale:
        badge = f'<span class="product-badge badge-sale">{sale}</span>'

    section_names = {v: k.split(' ')[1] for k, v in SECTIONS.items()}
    section_label = [k.split(" ", 1)[1] for k, v in SECTIONS.items() if v == section][0]

    card = f'\n<div class="product-card" data-category="{section}"><div class="product-image">{badge}<img src="{photo_url}" alt="{name}"></div><div class="product-info"><div class="product-category">{section_label} · {subsection}</div><h3 class="product-title">{name}</h3><p class="product-description">{description}</p><div class="product-price"><span class="price-current">฿{price}</span></div><div class="product-buttons"><button class="btn-primary">В корзину</button><button class="btn-wish">♡</button></div></div></div>'

    search = f'data-group="{section}"'
    pos = content.find(search)
    if pos == -1:
        return False

    grid_pos = content.find('<div class="products-grid">', pos)
    insert_pos = content.find('>', grid_pos) + 1
    content = content[:insert_pos] + card + content[insert_pos:]

    return update_file('shop.html', content, sha, f'Add {name} to {section}')

# KEYBOARDS
def main_keyboard():
    kb = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row('➕ Добавить карточку', '🗑 Удалить карточку')
    kb.row('👀 Посмотреть сайт')
    return kb

def sections_keyboard():
    kb = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    keys = list(SECTIONS.keys())
    for i in range(0, len(keys), 2):
        row = keys[i:i+2]
        kb.row(*row)
    kb.row('❌ Отмена')
    return kb

def subsections_keyboard(section):
    kb = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    subs = SUBSECTIONS.get(section, [])
    for i in range(0, len(subs), 2):
        row = subs[i:i+2]
        kb.row(*row)
    kb.row('❌ Отмена')
    return kb

def yes_no_keyboard():
    kb = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row('✅ Да — New 2026', '⬜ Нет')
    return kb

def cancel_keyboard():
    kb = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row('❌ Отмена')
    return kb

# HANDLERS
@bot.message_handler(commands=['start'])
def start(msg):
    if not ADMIN_IDS:
        print(f"Первый пользователь ID: {msg.from_user.id}")
    bot.send_message(msg.chat.id,
        f'👋 Привет!\n\nЭто бот управления каталогом *DesignPoint Studio*\n\nТвой ID: `{msg.from_user.id}`\nДобавь его в ADMIN\\_IDS в коде бота!',
        parse_mode='Markdown',
        reply_markup=main_keyboard())

@bot.message_handler(func=lambda m: m.text == '➕ Добавить карточку')
def add_start(msg):
    user_state[msg.chat.id] = {'action': 'add', 'step': 'section'}
    bot.send_message(msg.chat.id, '📂 Выбери раздел:', reply_markup=sections_keyboard())

@bot.message_handler(func=lambda m: m.text == '👀 Посмотреть сайт')
def view_site(msg):
    kb = telebot.types.InlineKeyboardMarkup()
    kb.add(telebot.types.InlineKeyboardButton('🌐 Открыть сайт', url='https://designpoint.studio/shop.html'))
    kb.add(telebot.types.InlineKeyboardButton('📱 Mini App', url='https://t.me/designpointstudio_bot'))
    bot.send_message(msg.chat.id, '🔗 Ссылки:', reply_markup=kb)

@bot.message_handler(func=lambda m: m.text == '❌ Отмена')
def cancel(msg):
    user_state.pop(msg.chat.id, None)
    bot.send_message(msg.chat.id, '❌ Отменено', reply_markup=main_keyboard())

@bot.message_handler(func=lambda m: m.text == '🗑 Удалить карточку')
def delete_start(msg):
    bot.send_message(msg.chat.id, '🗑 Функция удаления — выбери раздел:', reply_markup=sections_keyboard())
    user_state[msg.chat.id] = {'action': 'delete', 'step': 'section'}

@bot.message_handler(content_types=['photo'])
def handle_photo(msg):
    state = user_state.get(msg.chat.id, {})
    if state.get('step') == 'photo':
        bot.send_message(msg.chat.id, '⏳ Загружаю фото на сайт...')
        file_id = msg.photo[-1].file_id
        file_info = bot.get_file(file_id)
        photo_bytes = bot.download_file(file_info.file_path)
        filename = f'product_{file_id[-8:]}.jpg'
        photo_url = upload_image(photo_bytes, filename)
        if photo_url:
            state['photo_url'] = photo_url
            state['step'] = 'confirm'
            user_state[msg.chat.id] = state
            text = f"""✅ Фото загружено!

📋 *Проверь карточку:*
📂 Раздел: {state['section_name']}
📌 Подраздел: {state['subsection']}
🏷 Название: {state['name']}
📝 Описание: {state['description']}
💰 Цена: ฿{state['price']}
🏷 Скидка: {state.get('sale') or 'нет'}
✨ New 2026: {'да' if state.get('is_new') else 'нет'}

Публикуем на сайте?"""
            kb = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row('🚀 Публиковать!', '❌ Отмена')
            bot.send_message(msg.chat.id, text, parse_mode='Markdown', reply_markup=kb)
        else:
            bot.send_message(msg.chat.id, '❌ Ошибка загрузки фото. Попробуй ещё раз.')

@bot.message_handler(func=lambda m: True)
def handle_text(msg):
    state = user_state.get(msg.chat.id, {})
    step = state.get('step')
    text = msg.text

    if step == 'section':
        if text in SECTIONS:
            state['section'] = SECTIONS[text]
            state['section_name'] = text.split(' ', 1)[1]
            state['step'] = 'subsection'
            user_state[msg.chat.id] = state
            bot.send_message(msg.chat.id, '📌 Выбери подкатегорию:', reply_markup=subsections_keyboard(state['section']))
        else:
            bot.send_message(msg.chat.id, '⚠️ Выбери раздел из списка!')

    elif step == 'subsection':
        subs = SUBSECTIONS.get(state.get('section'), [])
        if text in subs:
            state['subsection'] = text
            state['step'] = 'name'
            user_state[msg.chat.id] = state
            bot.send_message(msg.chat.id, '✏️ Напиши *название товара*:', parse_mode='Markdown', reply_markup=cancel_keyboard())
        else:
            bot.send_message(msg.chat.id, '⚠️ Выбери подкатегорию из списка!')

    elif step == 'name':
        state['name'] = text
        state['step'] = 'description'
        user_state[msg.chat.id] = state
        bot.send_message(msg.chat.id, '📝 Напиши *описание* товара (материал, размеры, цвета):', parse_mode='Markdown')

    elif step == 'description':
        state['description'] = text
        state['step'] = 'price'
        user_state[msg.chat.id] = state
        bot.send_message(msg.chat.id, '💰 Укажи *цену* в батах (только цифры, например: 95000):', parse_mode='Markdown')

    elif step == 'price':
        state['price'] = text.replace(',','').replace(' ','')
        state['step'] = 'sale'
        user_state[msg.chat.id] = state
        bot.send_message(msg.chat.id, '🏷 Скидка? Напиши например *-15%* или отправь *нет*:', parse_mode='Markdown')

    elif step == 'sale':
        state['sale'] = '' if text.lower() == 'нет' else text
        state['step'] = 'is_new'
        user_state[msg.chat.id] = state
        bot.send_message(msg.chat.id, '✨ Пометить как *New 2026*?', parse_mode='Markdown', reply_markup=yes_no_keyboard())

    elif step == 'is_new':
        state['is_new'] = '✅' in text
        state['step'] = 'photo'
        user_state[msg.chat.id] = state
        bot.send_message(msg.chat.id, '📸 Теперь пришли *фото товара*:', parse_mode='Markdown', reply_markup=cancel_keyboard())

    elif step == 'confirm' and text == '🚀 Публиковать!':
        bot.send_message(msg.chat.id, '⏳ Публикую на сайте...')
        ok = add_card_to_html(
            state['section'], state['subsection'], state['name'],
            state['description'], state['price'], state.get('sale',''),
            state.get('is_new', False), state['photo_url']
        )
        user_state.pop(msg.chat.id, None)
        if ok:
            bot.send_message(msg.chat.id,
                f'✅ *{state["name"]}* опубликован!\n\nСайт обновится через 2-3 минуты 🚀',
                parse_mode='Markdown', reply_markup=main_keyboard())
        else:
            bot.send_message(msg.chat.id, '❌ Ошибка публикации. Попробуй ещё раз.', reply_markup=main_keyboard())

print("🤖 Бот запущен!")
bot.infinity_polling()
