import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from datetime import datetime

# =====================================================
# SOZLAMALAR - Bu yerda o'zgartiring!
# =====================================================
BOT_TOKEN = "8452122888:AAHE1peGXkOM_AiuKRn1aVpngqvV5wZsVrU"  # @BotFather dan token
ADMIN_ID = 8132914660  # @userinfobot dan ID
SPECIAL_ORDER_PHONE = "+998 94 081 05 86"  # Maxsus zakaz uchun

# Yetkazib berish tumanlari - KICHIK HARFDA
DELIVERY_DISTRICTS = ["mingbuloq mfy", "terakzor mfy", "bo'ston mfy"]

# =====================================================
# Logging
# =====================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# =====================================================
# Bot sozlash
# =====================================================
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# =====================================================
# States (Holatlar)
# =====================================================
class UserRegistration(StatesGroup):
    waiting_for_name = State()
    waiting_for_surname = State()
    waiting_for_phone = State()
    waiting_for_district = State()
    waiting_for_full_address = State()

class OrderProcess(StatesGroup):
    selecting_products = State()
    confirming_order = State()

# =====================================================
# Ma'lumotlar bazasi
# =====================================================
users_db = {}
orders_db = []
cart_db = {}  # Savat - user_id: [products]

# =====================================================
# Mahsulotlar
# =====================================================
PRODUCTS = {
    "fastfood": {
        "kfc_250": {"name": "🍗 KFC 250gr", "price": 22000, "desc": "Mazali tovuq go'shti, kartoshka fri, sous"},
        "lavash_25": {"name": "🌯 Lavash 25", "price": 25000, "desc": "Mol go'shti, sabzavotlar, sous, lavash"},
        "tandir": {"name": "🌮 Tandir Lavash", "price": 28000, "desc": "Tandirda pishirilgan lavash, go'sht, sabzavot"},
        "big_lavash": {"name": "🌯 Big Lavash", "price": 32000, "desc": "Katta o'lchamli lavash, ko'p go'sht"},
        "hotdog_10": {"name": "🌭 Xotdog 10", "price": 10000, "desc": "Klassik xotdog, sous"},
        "hotdog_12": {"name": "🌭 Xotdog 12", "price": 12000, "desc": "Katta xotdog, qo'shimcha sous"},
        "meat_hotdog": {"name": "🌭 Go'shtli Xotdog", "price": 15000, "desc": "Premium go'sht, maxsus sous"},
        "burger_20": {"name": "🍔 Gamburger 20", "price": 20000, "desc": "Klassik gamburger, kotlet, sabzavot"},
        "cheeseburger": {"name": "🍔 Chizburger 23", "price": 23000, "desc": "Gamburger + pishloq"},
    },
    "pizza": {
        "pepperoni": {"name": "🍕 Peperoni", "price": 45000, "desc": "Peperoni kolbasa, mozzarella, pomidor sousi"},
        "big_pepperoni": {"name": "🍕 Big Peperoni", "price": 65000, "desc": "Katta o'lcham peperoni pitsa"},
        "meat": {"name": "🍕 Go'shtli Pitsa", "price": 50000, "desc": "Turli xil go'shtlar, mozzarella"},
        "assarti": {"name": "🍕 Assarti 70", "price": 70000, "desc": "Aralash pitsa, turli ingredientlar"},
        "big_assarti": {"name": "🍕 Big Assarti", "price": 85000, "desc": "Katta aralash pitsa"},
    },
    "national": {
        "osh": {"name": "🍚 Osh", "price": 25000, "desc": "O'zbek milliy taomi - palov"},
        "manti": {"name": "🥟 Manti", "price": 20000, "desc": "Bug'da pishirilgan manti"},
        "shurva": {"name": "🍲 Shurva", "price": 18000, "desc": "Milliy sho'rva"},
        "lagmon": {"name": "🍜 Lag'mon", "price": 22000, "desc": "O'zbekcha lag'mon"},
        "qozonkabob": {"name": "🍖 Qozonkabob", "price": 30000, "desc": "Qozonda pishirilgan kabob"},
        "jiz": {"name": "🥘 Jiz", "price": 35000, "desc": "Milliy jiz taomi"},
        "bifshteks": {"name": "🥩 Bifshteks", "price": 30000, "desc": "Yumshoq bifshteks go'shti"},
    },
    "sweets": {
        "cake_120": {"name": "🎂 Tort 120", "price": 120000, "desc": "Standart tort (120,000 so'm)"},
        "cake_160": {"name": "🎂 Tort 160", "price": 160000, "desc": "Premium tort (160,000 so'm)"},
        "cake_180": {"name": "🎂 Tort 180", "price": 180000, "desc": "Deluxe tort (180,000 so'm)"},
        "napoleon": {"name": "🍰 Napoleon", "price": 15000, "desc": "Klassik napoleon tort"},
        "pirojniy_10": {"name": "🧁 Pirojniy 10", "price": 10000, "desc": "Kichik pirojniy"},
        "pirojniy_12": {"name": "🧁 Pirojniy 12", "price": 12000, "desc": "Katta pirojniy"},
        "tiramisu": {"name": "🍰 Tiramisu", "price": 25000, "desc": "Italyan shirinligi"},
    },
    "drinks": {
        "cola": {"name": "🥤 Coca-Cola 1L", "price": 8000, "desc": "Sovuq ichimlik"},
        "fanta": {"name": "🥤 Fanta 1L", "price": 8000, "desc": "Apelsinli ichimlik"},
        "tea": {"name": "☕ Choy", "price": 3000, "desc": "Qora/ko'k choy"},
        "coffee": {"name": "☕ Kofe", "price": 5000, "desc": "Amerikano/Cappuccino"},
    },
    "bread": {
        "non": {"name": "🍞 Oq Non", "price": 2000, "desc": "Tandirda pishirilgan non"},
        "patir": {"name": "🥖 Patir", "price": 3000, "desc": "Yog'li patir non"},
        "kulcha": {"name": "🥯 Kulcha", "price": 2500, "desc": "Kichik kulcha non"},
    }
}

CATEGORY_NAMES = {
    "fastfood": "🍔 Fast-Food",
    "pizza": "🍕 Pitsalar",
    "national": "🍲 Milliy taomlar",
    "sweets": "🍰 Shirinliklar",
    "drinks": "🥤 Ichimliklar",
    "bread": "🍞 Non mahsulotlari"
}

# =====================================================
# Yordamchi funksiyalar
# =====================================================

def validate_name(name):
    """Ism/Familiya tekshirish - 3 harfdan kam bo'lmasligi kerak"""
    if len(name.strip()) < 3:
        return False
    return True

def validate_district(district):
    """MFY tekshirish - TUZATILGAN"""
    # Kichik harfga o'girib, bo'sh joylarni tozalash
    district_clean = district.lower().strip()
    return district_clean in DELIVERY_DISTRICTS

def format_price(price):
    """Narxni formatlash"""
    return f"{price:,}".replace(",", " ")

def get_cart_total(user_id):
    """Savat umumiy summasini hisoblash"""
    if user_id not in cart_db or not cart_db[user_id]:
        return 0
    total = sum(item['price'] for item in cart_db[user_id])
    return total

def get_cart_text(user_id):
    """Savat matnini olish"""
    if user_id not in cart_db or not cart_db[user_id]:
        return "🛒 Savatingiz bo'sh"
    
    text = "🛒 <b>Sizning savatingiz:</b>\n\n"
    for idx, item in enumerate(cart_db[user_id], 1):
        text += f"{idx}. {item['name']}\n   💰 {format_price(item['price'])} so'm\n\n"
    
    total = get_cart_total(user_id)
    text += f"━━━━━━━━━━━━━━━━\n"
    text += f"<b>JAMI: {format_price(total)} so'm</b>"
    
    return text

# =====================================================
# Klaviaturalar
# =====================================================

def get_main_menu():
    """Asosiy menyu"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🍔 Fast-Food", callback_data="cat_fastfood")],
        [InlineKeyboardButton(text="🍕 Pitsalar", callback_data="cat_pizza")],
        [InlineKeyboardButton(text="🍲 Milliy taomlar", callback_data="cat_national")],
        [InlineKeyboardButton(text="🍰 Shirinliklar", callback_data="cat_sweets")],
        [InlineKeyboardButton(text="🥤 Ichimliklar", callback_data="cat_drinks")],
        [InlineKeyboardButton(text="🍞 Non mahsulotlari", callback_data="cat_bread")],
        [InlineKeyboardButton(text="📞 Alohida zakaz berish", callback_data="special_order")],
        [InlineKeyboardButton(text="ℹ️ Ma'lumot", callback_data="info")]
    ])
    return keyboard

def get_category_products(category):
    """Kategoriya mahsulotlari"""
    products = PRODUCTS[category]
    buttons = []
    
    for product_id, product in products.items():
        price_text = format_price(product['price'])
        buttons.append([InlineKeyboardButton(
            text=f"{product['name']} - {price_text}",
            callback_data=f"product_{category}_{product_id}"
        )])
    
    buttons.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_product_keyboard(category, product_id, user_id):
    """Mahsulot uchun klaviatura"""
    buttons = [
        [InlineKeyboardButton(text="➕ Savatga qo'shish", callback_data=f"add_{category}_{product_id}")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"cat_{category}")]
    ]
    
    # Agar savatda mahsulot bo'lsa
    if user_id in cart_db and cart_db[user_id]:
        buttons.insert(1, [InlineKeyboardButton(text="🛒 Savatni ko'rish", callback_data="view_cart")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_cart_keyboard():
    """Savat klaviaturasi"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Buyurtma berish", callback_data="checkout")],
        [InlineKeyboardButton(text="🗑 Savatni tozalash", callback_data="clear_cart")],
        [InlineKeyboardButton(text="➕ Yana mahsulot qo'shish", callback_data="back_menu")],
    ])
    return keyboard

def get_phone_keyboard():
    """Telefon klaviaturasi"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard

def get_district_keyboard():
    """Tuman klaviaturasi - TUZATILGAN"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Mingbuloq MFY"), KeyboardButton(text="Bo'ston MFY")],
            [KeyboardButton(text="Terakzor MFY")] 
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard

# =====================================================
# Handlerlar - Ro'yxatdan o'tish
# =====================================================

@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    """Start buyrug'i"""
    user_id = message.from_user.id
    
    # Savatni tozalash
    if user_id in cart_db:
        cart_db[user_id] = []
    
    # Ro'yxatdan o'tganligini tekshirish
    if user_id not in users_db:
        await message.answer(
            "👋 <b>Assalomu alaykum!</b>\n\n"
            "🍽️ <b>Turon kafesining botiga xush kelibsiz!</b>\n\n"
            "📝 Buyurtma berish uchun avval ro'yxatdan o'ting.\n\n"
            "✍️ Ismingizni kiriting:\n"
            "<i>(Siz bilan bog'lanishimiz uchun iltimos ismingizni to'liq yozing!)</i>",
            parse_mode="HTML"
        )
        await state.set_state(UserRegistration.waiting_for_name)
    else:
        user = users_db[user_id]
        await message.answer(
            f"👋 Xush kelibsiz, <b>{user['name']} {user['surname']}</b>!\n\n"
            f"🍽️ Menyudan tanlang:",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )

@dp.message(UserRegistration.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    """Ism qabul qilish"""
    name = message.text.strip()
    
    if not validate_name(name):
        await message.answer(
            "❌ Ism kamida <b>3 ta harf</b> bo'lishi kerak!\n\n"
            "Iltimos, to'g'ri ism kiriting:",
            parse_mode="HTML"
        )
        return
    
    await state.update_data(name=name)
    await message.answer(
        "✅ Yaxshi!\n\n"
        "👤 Endi familiyangizni kiriting:\n"
        "<i>(Kamida 3 ta harf bo'lishi kerak)</i>",
        parse_mode="HTML"
    )
    await state.set_state(UserRegistration.waiting_for_surname)

@dp.message(UserRegistration.waiting_for_surname)
async def process_surname(message: Message, state: FSMContext):
    """Familiya qabul qilish"""
    surname = message.text.strip()
    
    if not validate_name(surname):
        await message.answer(
            "❌ Familiya kamida <b>3 ta harf</b> bo'lishi kerak!\n\n"
            "Iltimos, to'g'ri familiya kiriting:",
            parse_mode="HTML"
        )
        return
    
    await state.update_data(surname=surname)
    await message.answer(
        "✅ Ajoyib!\n\n"
        "📱 Endi telefon raqamingizni yuboring:",
        reply_markup=get_phone_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(UserRegistration.waiting_for_phone)

@dp.message(UserRegistration.waiting_for_phone)
async def process_phone(message: Message, state: FSMContext):
    """Telefon qabul qilish"""
    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text.strip()
    
    await state.update_data(phone=phone)
    await message.answer(
        "✅ Qabul qilindi!\n\n"
        "📍 Qaysi MFY da yashaysiz?\n"
        "<i>(Bizning yetkazib berish xizmati faqat Ulug'nor tumanida mavjud)</i>",
        reply_markup=get_district_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(UserRegistration.waiting_for_district)

@dp.message(UserRegistration.waiting_for_district)
async def process_district(message: Message, state: FSMContext):
    """Tuman qabul qilish - TUZATILGAN"""
    district = message.text.strip()
    
    if not validate_district(district):
        await message.answer(
            "❌ <b>Afsuski, bu MFY ga hozircha yetkazib berish xizmati mavjud emas!</b>\n\n"
            "📍 Yetkazib beriladigan MFYlar:\n"
            "• Mingbuloq MFY\n"
            "• Terakzor MFY\n"
            "• Bo'ston MFY\n\n"
            "Iltimos, yuqoridagi birini tanlang:",
            reply_markup=get_district_keyboard(),
            parse_mode="HTML"
        )
        return
    
    await state.update_data(district=district)
    await message.answer(
        "✅ Ajoyib! Sizning manzilingizga yetkazib beramiz!\n\n"
        "🏠 Endi ko'cha manzilingizni kiriting:\n"
        "<i>(Masalan: Maktab ko'cha 1-uy)</i>",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="HTML"
    )
    await state.set_state(UserRegistration.waiting_for_full_address)

@dp.message(UserRegistration.waiting_for_full_address)
async def process_address(message: Message, state: FSMContext):
    """Manzil qabul qilish va ro'yxatdan o'tkazish"""
    user_data = await state.get_data()
    user_id = message.from_user.id
    
    # Foydalanuvchini saqlash
    users_db[user_id] = {
        "name": user_data["name"],
        "surname": user_data["surname"],
        "phone": user_data["phone"],
        "district": user_data["district"],
        "address": message.text.strip(),
        "username": message.from_user.username or "Yo'q",
        "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Savatni yaratish
    cart_db[user_id] = []
    
    await message.answer(
        f"✅ <b>Ro'yxatdan muvaffaqiyatli o'tdingiz!</b>\n\n"
        f"👤 <b>Sizning ma'lumotlaringiz:</b>\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"Ism-familiya: {user_data['name']} {user_data['surname']}\n"
        f"📱 Telefon: {user_data['phone']}\n"
        f"📍 MFY: {user_data['district']}\n"
        f"🏠 Manzil: {message.text.strip()}\n"
        f"━━━━━━━━━━━━━━━━\n\n"
        f"🍽️ Endi menyudan tanlang:",
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )
    
    # Adminga xabar
    try:
        admin_msg = (
            f"🆕 <b>YANGI FOYDALANUVCHI RO'YXATDAN O'TDI!</b>\n\n"
            f"👤 {user_data['name']} {user_data['surname']}\n"
            f"📱 {user_data['phone']}\n"
            f"📍 MFY: {user_data['district']}\n"
            f"🏠 Manzil: {message.text.strip()}\n"
            f"👤 @{message.from_user.username or 'Yo\'q'}\n"
            f"🆔 ID: {user_id}\n"
            f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        await bot.send_message(ADMIN_ID, admin_msg, parse_mode="HTML")
    except Exception as e:
        logging.error(f"Admin xabari yuborishda xato: {e}")
    
    await state.clear()

# =====================================================
# Handlerlar - Kategoriya va Mahsulotlar
# =====================================================

@dp.callback_query(F.data.startswith("cat_"))
async def show_category(callback: CallbackQuery):
    """Kategoriya ko'rsatish"""
    category = callback.data.split("_")[1]
    category_name = CATEGORY_NAMES[category]
    
    await callback.message.edit_text(
        f"{category_name}\n\n📋 Mahsulotlarni tanlang:",
        reply_markup=get_category_products(category)
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("product_"))
async def show_product(callback: CallbackQuery):
    """Mahsulot ko'rsatish"""
    # product_pizza_big_pepperoni -> ['product', 'pizza', 'big_pepperoni']
    parts = callback.data.split("_", 2)  # Faqat 2 marta split qilish
    category = parts[1]
    product_id = parts[2]
    user_id = callback.from_user.id
    
    product = PRODUCTS[category][product_id]
    price_text = format_price(product['price'])
    
    await callback.message.edit_text(
        f"📦 <b>{product['name']}</b>\n\n"
        f"📝 {product['desc']}\n\n"
        f"💰 Narxi: <b>{price_text} so'm</b>",
        reply_markup=get_product_keyboard(category, product_id, user_id),
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("add_"))
async def add_to_cart(callback: CallbackQuery):
    """Savatga qo'shish"""
    # add_pizza_big_pepperoni -> ['add', 'pizza', 'big_pepperoni']
    parts = callback.data.split("_", 2)  # Faqat 2 marta split qilish
    category = parts[1]
    product_id = parts[2]
    user_id = callback.from_user.id
    
    # Savatni yaratish (agar yo'q bo'lsa)
    if user_id not in cart_db:
        cart_db[user_id] = []
    
    product = PRODUCTS[category][product_id]
    
    # Savatga qo'shish
    cart_db[user_id].append({
        "name": product['name'],
        "price": product['price'],
        "desc": product['desc'],
        "category": category,
        "product_id": product_id
    })
    
    price_text = format_price(product['price'])
    
    await callback.message.edit_text(
        f"✅ <b>Savatga qo'shildi!</b>\n\n"
        f"📦 {product['name']}\n"
        f"💰 {price_text} so'm\n\n"
        f"🛒 Savatdagi mahsulotlar: <b>{len(cart_db[user_id])} ta</b>\n"
        f"💵 Jami: <b>{format_price(get_cart_total(user_id))} so'm</b>",
        reply_markup=get_cart_keyboard(),
        parse_mode="HTML"
    )
    
    await callback.answer("✅ Savatga qo'shildi!", show_alert=False)

@dp.callback_query(F.data == "view_cart")
async def view_cart(callback: CallbackQuery):
    """Savatni ko'rish"""
    user_id = callback.from_user.id
    
    if user_id not in cart_db or not cart_db[user_id]:
        await callback.answer("🛒 Savatingiz bo'sh!", show_alert=True)
        return
    
    cart_text = get_cart_text(user_id)
    
    await callback.message.edit_text(
        cart_text,
        reply_markup=get_cart_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data == "clear_cart")
async def clear_cart(callback: CallbackQuery):
    """Savatni tozalash"""
    user_id = callback.from_user.id
    cart_db[user_id] = []
    
    await callback.message.edit_text(
        "🗑 <b>Savat tozalandi!</b>\n\n"
        "🍽️ Menyudan yangidan tanlashingiz mumkin:",
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )
    await callback.answer("🗑 Savat tozalandi!")

@dp.callback_query(F.data == "checkout")
async def checkout(callback: CallbackQuery):
    """Buyurtma berish"""
    user_id = callback.from_user.id
    
    if user_id not in users_db:
        await callback.answer("❌ Iltimos, /start ni bosing!", show_alert=True)
        return
    
    if user_id not in cart_db or not cart_db[user_id]:
        await callback.answer("🛒 Savatingiz bo'sh!", show_alert=True)
        return
    
    user = users_db[user_id]
    cart_items = cart_db[user_id]
    
    # Buyurtma raqami
    order_id = len(orders_db) + 1
    
    # Buyurtmani saqlash
    orders_db.append({
        "id": order_id,
        "user_id": user_id,
        "items": cart_items.copy(),
        "total": get_cart_total(user_id),
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    
    # Mijozga xabar
    order_text = f"✅ <b>BUYURTMA QABUL QILINDI!</b>\n\n"
    order_text += f"🔢 Buyurtma raqami: <b>#{order_id}</b>\n\n"
    order_text += f"📦 <b>Mahsulotlar:</b>\n"
    
    for idx, item in enumerate(cart_items, 1):
        order_text += f"{idx}. {item['name']}\n   💰 {format_price(item['price'])} so'm\n"
    
    order_text += f"\n━━━━━━━━━━━━━━━━\n"
    order_text += f"<b>JAMI: {format_price(get_cart_total(user_id))} so'm</b>\n"
    order_text += f"━━━━━━━━━━━━━━━━\n\n"
    order_text += f"📞 Tez orada operatorlarimiz siz bilan bog'lanadi!\n"
    order_text += f"⏰ Yetkazib berish vaqti: 30-45 daqiqa"
    
    # Buyurtma tasdiqlanganidan keyin menu bilan
    order_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🍽️ Asosiy menyu", callback_data="back_menu")]
    ])
    
    await callback.message.edit_text(
        order_text,
        reply_markup=order_keyboard,
        parse_mode="HTML"
    )
    
    # Adminga batafsil xabar
    admin_msg = f"🔔 <b>YANGI BUYURTMA #{order_id}</b>\n\n"
    admin_msg += f"📦 <b>MAHSULOTLAR:</b>\n"
    
    for idx, item in enumerate(cart_items, 1):
        admin_msg += f"{idx}. {item['name']}\n"
        admin_msg += f"   💰 {format_price(item['price'])} so'm\n"
        admin_msg += f"   📝 {item['desc']}\n\n"
    
    admin_msg += f"━━━━━━━━━━━━━━━━\n"
    admin_msg += f"<b>JAMI: {format_price(get_cart_total(user_id))} so'm</b>\n"
    admin_msg += f"━━━━━━━━━━━━━━━━\n\n"
    admin_msg += f"👤 <b>BUYURTMACHI:</b>\n"
    admin_msg += f"Ism: {user['name']} {user['surname']}\n"
    admin_msg += f"📱 Telefon: {user['phone']}\n"
    admin_msg += f"📍 Tuman: {user['district']}\n"
    admin_msg += f"🏠 Manzil: {user['address']}\n"
    admin_msg += f"👤 Username: @{user['username']}\n"
    admin_msg += f"🆔 User ID: {user_id}\n\n"
    admin_msg += f"📅 Vaqt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    
    try:
        await bot.send_message(ADMIN_ID, admin_msg, parse_mode="HTML")
    except Exception as e:
        logging.error(f"Admin xabari yuborishda xato: {e}")
    
    # Savatni tozalash
    cart_db[user_id] = []
    
    await callback.answer("✅ Buyurtma yuborildi!", show_alert=True)

@dp.callback_query(F.data == "back_menu")
async def back_to_menu(callback: CallbackQuery):
    """Asosiy menyuga qaytish"""
    await callback.message.edit_text(
        "🍽️ Menyudan tanlang:",
        reply_markup=get_main_menu()
    )
    await callback.answer()

@dp.callback_query(F.data == "special_order")
async def special_order(callback: CallbackQuery):
    """Alohida zakaz"""
    await callback.answer()
    await callback.message.answer(
        f"📞 <b>ALOHIDA ZAKAZ BERISH</b>\n\n"
        f"🎂 Tort va maxsus zakaz uchun to'g'ridan quyidagi raqamga qo'ng'iroq qiling:\n\n"
        f"📱 <code>{SPECIAL_ORDER_PHONE}</code>\n\n"
        f"🕐 Ish vaqti: 08:00 - 19:00\n\n"
        f"💬 Operator sizga tort modellarini ko'rsatadi va takliflar beradi.",
        parse_mode="HTML"
    )

@dp.callback_query(F.data == "info")
async def show_info(callback: CallbackQuery):
    """Ma'lumot ko'rsatish"""
    await callback.answer()
    await callback.message.answer(
        "ℹ️ <b>TURON KAFE</b>\n\n"
        "📞 Telefon: +998 937960224\n"
        "🎂 Tort zakaz: " + SPECIAL_ORDER_PHONE + "\n"
        "📱 Telegram: @turon_kafe\n"
        "📍 Manzil: Ulug'nor tumani, Terakzor MFY\n\n"
        "🕐 Ish vaqti: 8:00 - 23:00 (har kuni)\n\n"
        "🚚 <b>Yetkazib beriladigan MFYlar:</b>\n"
        "• Mingbuloq MFY\n"
        "• Terakzor MFY\n"
        "• Bo'ston MFY\n\n"
        "🍕 Eng mazali taomlar\n"
        "🚚 Tez yetkazib berish (30-45 min)\n"
        "💰 Qulay narxlar\n"
        "⭐ Yuqori sifat",
        parse_mode="HTML"
    )

# =====================================================
# Boshqa xabarlar
# =====================================================

@dp.message()
async def other_messages(message: Message):
    """Boshqa barcha xabarlar"""
    await message.answer(
        "❓ Botdan foydalanish uchun /start buyrug'ini bosing!"
    )

# =====================================================
# Botni ishga tushirish
# =====================================================

async def main():
    """Bot ishga tushirish"""
    print("═" * 60)
    print("🍽️  TURON KAFE BOT - TUZATILGAN VERSIYA")
    print("═" * 60)
    print(f"✅ Bot token: {BOT_TOKEN[:15]}...{BOT_TOKEN[-10:]}")
    print(f"✅ Admin ID: {ADMIN_ID}")
    print(f"✅ Maxsus zakaz: {SPECIAL_ORDER_PHONE}")
    print(f"✅ Yetkazib berish: Mingbuloq MFY, Terakzor MFY, Bo'ston MFY")
    print("═" * 60)
    print("🚀 Bot muvaffaqiyatli ishga tushdi!")
    print("📱 Telegram da botga /start yuboring")
    print("⏹️  To'xtatish: Ctrl+C")
    print("═" * 60)
    
    await dp.start_polling(bot, skip_updates=True)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n" + "═" * 60)
        print("🛑 Bot to'xtatildi!")
        print("═" * 60)
    except Exception as e:
        print(f"❌ XATOLIK: {e}")