import logging
import os
from dotenv import load_dotenv

from telegram import (
    Update, InlineKeyboardMarkup, InlineKeyboardButton,
    WebAppInfo, MenuButtonWebApp, BotCommand
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)

import yookassa
from yookassa import Payment, Configuration

# Загружаем .env
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# Конфигурация ЮKassa
Configuration.account_id = os.getenv("SHOP_ID")
Configuration.secret_key = os.getenv("SECRET_KEY")

# URL вашего сайта
SITE_URL = os.getenv("SITE_URL")
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Прокси (если нужен)
PROXY_URL = os.getenv("PROXY_URL")  # http://login:pass@ip:port

# Товары
PRODUCTS = {
    "bez_koles": {"name": 'Велосипед "Без колес"', "price": 1800.00},
    "bez_ramy": {"name": 'Велосипед "Без рамы"', "price": 2500.00},
    "kvadratnye": {"name": 'Велосипед "Квадратные колеса"', "price": 3200.00},
    "rul_surpriz": {"name": 'Велосипед "Руль-сюрприз"', "price": 2000.00},
    "cep_zmeya": {"name": 'Велосипед "Цепь-змея"', "price": 2100.00},
    "sedlo_nevidimka": {"name": 'Велосипед "Седло-невидимка"', "price": 1500.00},
    "tormoza_surpriz": {"name": 'Велосипед "Тормоза-сюрприз"', "price": 2800.00},
    "pedalnyi_kvest": {"name": 'Велосипед "Педальный квест"', "price": 2300.00},
    "vip": {"name": 'Vip-Эксклюзив (Все включено)', "price": 5000.00},
}


# ========== КОМАНДА /start ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Установка кнопки меню
    await context.bot.set_chat_menu_button(
        chat_id=update.effective_chat.id,
        menu_button=MenuButtonWebApp(
            text="🌐 Наш сайт",
            web_app=WebAppInfo(url=SITE_URL)
        )
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚲 Каталог велосипедов", callback_data="catalog")],
        [InlineKeyboardButton("🌐 Открыть наш сайт", web_app=WebAppInfo(url=SITE_URL))],
        [InlineKeyboardButton("ℹ️ О нас", callback_data="about")],
        [InlineKeyboardButton("🛒 Как заказать", callback_data="howto")],
    ])

    await update.message.reply_text(
        "👋 *Добро пожаловать в прокат сломанных велосипедов!*\n\n"
        "🚲 Велосипеды, которые не доедут — по супер ценам!\n"
        "📍 Точки проката по всей РФ\n\n"
        "👇 Выберите действие:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )


# ========== КАТАЛОГ ==========
async def catalog(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton('🚲 "Без колес" — 1 800 ₽', callback_data="buy_bez_koles")],
        [InlineKeyboardButton('🔧 "Без рамы" — 2 500 ₽', callback_data="buy_bez_ramy")],
        [InlineKeyboardButton('🔲 "Квадратные колеса" — 3 200 ₽', callback_data="buy_kvadratnye")],
        [InlineKeyboardButton('🎁 "Руль-сюрприз" — 2 000 ₽', callback_data="buy_rul_surpriz")],
        [InlineKeyboardButton('🐍 "Цепь-змея" — 2 100 ₽', callback_data="buy_cep_zmeya")],
        [InlineKeyboardButton('👻 "Седло-невидимка" — 1 500 ₽', callback_data="buy_sedlo_nevidimka")],
        [InlineKeyboardButton('⚠️ "Тормоза-сюрприз" — 2 800 ₽', callback_data="buy_tormoza_surpriz")],
        [InlineKeyboardButton('🗺️ "Педальный квест" — 2 300 ₽', callback_data="buy_pedalnyi_kvest")],
        [InlineKeyboardButton('👑 Vip-Эксклюзив — 5 000 ₽', callback_data="buy_vip")],
        [InlineKeyboardButton("◀️ Назад в меню", callback_data="back_to_menu")],
    ])

    await query.edit_message_text(
        "🚲 *Каталог сломанных велосипедов*\n\nВыберите товар:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )


# ========== ПОКУПКА ==========
async def process_buy(query, product_id: str):
    product = PRODUCTS.get(product_id)
    if not product:
        await query.answer("Товар не найден", show_alert=True)
        return

    await query.answer()

    try:
        payment = Payment.create({
            "amount": {"value": str(product["price"]), "currency": "RUB"},
            "confirmation": {"type": "redirect", "return_url": SITE_URL},
            "capture": True,
            "description": f"Аренда: {product['name']}",
        })

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Перейти к оплате (ЮKassa)", url=payment.confirmation.confirmation_url)],
            [InlineKeyboardButton("◀️ Назад в каталог", callback_data="catalog")],
        ])

        await query.edit_message_text(
            f"✅ *Заказ оформлен!*\n\n"
            f"🚲 *Товар:* {product['name']}\n"
            f"💰 *Сумма:* {product['price']:.2f} ₽\n\n"
            f"Нажмите кнопку ниже для оплаты:",
            parse_mode="Markdown",
            reply_markup=keyboard
        )

    except Exception as e:
        logging.error(f"Ошибка платежа: {e}")
        await query.message.reply_text("⚠️ Ошибка при создании платежа.")


# ========== ОБРАБОТЧИКИ ТОВАРОВ ==========
async def buy_bez_koles(update: Update, context): await process_buy(update.callback_query, "bez_koles")
async def buy_bez_ramy(update: Update, context): await process_buy(update.callback_query, "bez_ramy")
async def buy_kvadratnye(update: Update, context): await process_buy(update.callback_query, "kvadratnye")
async def buy_rul_surpriz(update: Update, context): await process_buy(update.callback_query, "rul_surpriz")
async def buy_cep_zmeya(update: Update, context): await process_buy(update.callback_query, "cep_zmeya")
async def buy_sedlo_nevidimka(update: Update, context): await process_buy(update.callback_query, "sedlo_nevidimka")
async def buy_tormoza_surpriz(update: Update, context): await process_buy(update.callback_query, "tormoza_surpriz")
async def buy_pedalnyi_kvest(update: Update, context): await process_buy(update.callback_query, "pedalnyi_kvest")
async def buy_vip(update: Update, context): await process_buy(update.callback_query, "vip")


# ========== НАЗАД В МЕНЮ ==========
async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚲 Каталог велосипедов", callback_data="catalog")],
        [InlineKeyboardButton("🌐 Открыть наш сайт", web_app=WebAppInfo(url=SITE_URL))],
        [InlineKeyboardButton("ℹ️ О нас", callback_data="about")],
    ])

    await query.edit_message_text(
        "👋 *Главное меню*\n\nВыберите действие:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )


# ========== О НАС ==========
async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Назад в меню", callback_data="back_to_menu")]
    ])

    await query.edit_message_text(
        "🚲 *Прокат сломанных велосипедов*\n\n"
        "Мы — лидеры в сфере эмоционального велосипедного опыта.\n\n"
        "📍 Более 50 точек в РФ\n📞 8-800-НЕ-ЕДЕТ",
        parse_mode="Markdown",
        reply_markup=keyboard
    )


# ========== КАК ЗАКАЗАТЬ ==========
async def howto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚲 Перейти в каталог", callback_data="catalog")],
        [InlineKeyboardButton("◀️ Назад в меню", callback_data="back_to_menu")],
    ])

    await query.edit_message_text(
        "📋 *Как заказать через бота:*\n\n"
        "1️⃣ Нажмите *«Каталог велосипедов»*\n"
        "2️⃣ Выберите понравившийся велосипед\n"
        "3️⃣ Нажмите *«Перейти к оплате»*\n"
        "4️⃣ Оплатите через ЮKassa\n"
        "5️⃣ Получите подтверждение\n\n"
        "✅ Готово! Ждём вас в пункте проката.",
        parse_mode="Markdown",
        reply_markup=keyboard
    )


# ========== КОМАНДА /menu ==========
async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)


# ========== КОМАНДА /catalog ==========
async def catalog_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton('🚲 "Без колес" — 1 800 ₽', callback_data="buy_bez_koles")],
        [InlineKeyboardButton('🔧 "Без рамы" — 2 500 ₽', callback_data="buy_bez_ramy")],
        [InlineKeyboardButton('🔲 "Квадратные колеса" — 3 200 ₽', callback_data="buy_kvadratnye")],
        [InlineKeyboardButton('🎁 "Руль-сюрприз" — 2 000 ₽', callback_data="buy_rul_surpriz")],
        [InlineKeyboardButton('🐍 "Цепь-змея" — 2 100 ₽', callback_data="buy_cep_zmeya")],
        [InlineKeyboardButton('👻 "Седло-невидимка" — 1 500 ₽', callback_data="buy_sedlo_nevidimka")],
        [InlineKeyboardButton('⚠️ "Тормоза-сюрприз" — 2 800 ₽', callback_data="buy_tormoza_surpriz")],
        [InlineKeyboardButton('🗺️ "Педальный квест" — 2 300 ₽', callback_data="buy_pedalnyi_kvest")],
        [InlineKeyboardButton('👑 Vip-Эксклюзив — 5 000 ₽', callback_data="buy_vip")],
        [InlineKeyboardButton("◀️ Назад в меню", callback_data="back_to_menu")],
    ])

    await update.message.reply_text(
        "🚲 *Каталог сломанных велосипедов*\n\nВыберите товар:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )


# ========== КОМАНДА /site ==========
async def site(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Открыть наш сайт", web_app=WebAppInfo(url=SITE_URL))]
    ])
    await update.message.reply_text("🌐 Нажмите кнопку:", reply_markup=keyboard)


# ========== ОТЛАДОЧНЫЙ ОБРАБОТЧИК ==========
async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ловит все текстовые сообщения, которые не являются командами"""
    await update.message.reply_text(f"✅ Бот работает!\nВы написали: {update.message.text}")


# ========== ЗАПУСК ==========
def main():
    if PROXY_URL:
        application = (
            ApplicationBuilder()
            .token(BOT_TOKEN)
            .proxy_url(PROXY_URL)
            .get_updates_proxy_url(PROXY_URL)
            .connect_timeout(60)
            .read_timeout(60)
            .write_timeout(60)
            .pool_timeout(60)
            .build()
        )
    else:
        application = (
            ApplicationBuilder()
            .token(BOT_TOKEN)
            .connect_timeout(60)
            .read_timeout(60)
            .write_timeout(60)
            .pool_timeout(60)
            .build()
        )

    # Команды
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("menu", menu))
    application.add_handler(CommandHandler("catalog", catalog_cmd))
    application.add_handler(CommandHandler("site", site))

    # ОТЛАДКА — ловит обычные сообщения
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))

    # Callback-обработчики
    application.add_handler(CallbackQueryHandler(catalog, pattern="catalog"))
    application.add_handler(CallbackQueryHandler(buy_bez_koles, pattern="buy_bez_koles"))
    application.add_handler(CallbackQueryHandler(buy_bez_ramy, pattern="buy_bez_ramy"))
    application.add_handler(CallbackQueryHandler(buy_kvadratnye, pattern="buy_kvadratnye"))
    application.add_handler(CallbackQueryHandler(buy_rul_surpriz, pattern="buy_rul_surpriz"))
    application.add_handler(CallbackQueryHandler(buy_cep_zmeya, pattern="buy_cep_zmeya"))
    application.add_handler(CallbackQueryHandler(buy_sedlo_nevidimka, pattern="buy_sedlo_nevidimka"))
    application.add_handler(CallbackQueryHandler(buy_tormoza_surpriz, pattern="buy_tormoza_surpriz"))
    application.add_handler(CallbackQueryHandler(buy_pedalnyi_kvest, pattern="buy_pedalnyi_kvest"))
    application.add_handler(CallbackQueryHandler(buy_vip, pattern="buy_vip"))
    application.add_handler(CallbackQueryHandler(back_to_menu, pattern="back_to_menu"))
    application.add_handler(CallbackQueryHandler(about, pattern="about"))
    application.add_handler(CallbackQueryHandler(howto, pattern="howto"))

    # Запуск
    application.run_polling()


if __name__ == "__main__":
    main()