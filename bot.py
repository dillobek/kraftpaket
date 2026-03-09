import logging
import requests

from aiogram import Bot, Dispatcher, types, executor
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo, LabeledPrice, InlineKeyboardMarkup, \
    InlineKeyboardButton

API_TOKEN = "8480056016:AAG5uQrsrLojIlZV57MSZrjF4dFISGVn3jM"
API_BASE = "https://d101-213-230-124-241.ngrok-free.app"
#API_BASE = "https://aipixel.uz"

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot, storage=MemoryStorage())


# =========================
# FSM
# =========================
class Registration(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()


class CheckoutFSM(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_address = State()


# =========================
# Keyboards
# =========================
def webapp_keyboard():
    kb = InlineKeyboardMarkup()

    kb.add(
        InlineKeyboardButton(
            text="🛍 Do'konni ochish",
            web_app=WebAppInfo(url=API_BASE)
        )
    )

    return kb


def phone_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(KeyboardButton("Kontaktni yuborish", request_contact=True))
    return kb


# =========================================================
# /start
# =========================================================
@dp.message_handler(commands=['start'], state="*")
async def start_handler(message: types.Message, state: FSMContext):
    await state.finish()

    args = message.get_args()

    # =========================
    # CHECKOUT FLOW
    # =========================
    if args.startswith("checkout_"):
        checkout_id = int(args.split("_")[1])
        await state.update_data(checkout_id=checkout_id)
        await message.answer("🧾 Ismingizni kiriting:")
        await CheckoutFSM.waiting_for_name.set()
        return

    # =========================
    # CUSTOMER CHECK API
    # =========================
    try:
        resp = requests.get(
            f"{API_BASE}/api/telegram/customer/",
            params={"telegram_id": message.from_user.id},
            timeout=10
        )

        data = resp.json()

        if data.get("exists"):
            await message.answer(
                f"Xush kelibsiz, {data['full_name']}!",
                reply_markup=webapp_keyboard()
            )
        else:
            await message.answer(
                "Ro'yxatdan o'tish uchun ismingizni kiriting:"
            )
            await Registration.waiting_for_name.set()

    except Exception as e:
        logging.exception("API error")
        await message.answer("❌ Server bilan bog'lanib bo'lmadi.")


# =========================================================
# REGISTRATION
# =========================================================
@dp.message_handler(state=Registration.waiting_for_name)
async def reg_name(message: types.Message, state: FSMContext):
    await state.update_data(full_name=message.text)

    await message.answer(
        "📞 Telefon raqamingizni yuboring:",
        reply_markup=phone_keyboard()
    )
    await Registration.waiting_for_phone.set()


@dp.message_handler(state=Registration.waiting_for_phone, content_types=['text', 'contact'])
async def reg_phone(message: types.Message, state: FSMContext):

    phone = message.contact.phone_number if message.contact else message.text
    data = await state.get_data()

    try:
        requests.post(
            f"{API_BASE}/api/telegram/customer/",
            json={
                "telegram_id": message.from_user.id,
                "full_name": data["full_name"],
                "phone_number": phone
            },
            timeout=10
        )
    except:
        await message.answer("❌ Server xatosi")
        return

    await state.finish()
    await message.answer(
        "✅ Muvaffaqiyatli ro'yxatdan o'tdingiz!",
        reply_markup=webapp_keyboard()
    )


# =========================================================
# CHECKOUT FLOW
# =========================================================
@dp.message_handler(state=CheckoutFSM.waiting_for_name)
async def checkout_name(message: types.Message, state: FSMContext):
    await state.update_data(full_name=message.text)

    await message.answer(
        "📞 Telefon raqamingiz:",
        reply_markup=phone_keyboard()
    )
    await CheckoutFSM.waiting_for_phone.set()


@dp.message_handler(state=CheckoutFSM.waiting_for_phone, content_types=['text', 'contact'])
async def checkout_phone(message: types.Message, state: FSMContext):
    phone = message.contact.phone_number if message.contact else message.text
    await state.update_data(phone=phone)

    await message.answer("📍 Manzilni kiriting:")
    await CheckoutFSM.waiting_for_address.set()


@dp.message_handler(state=CheckoutFSM.waiting_for_address)
async def checkout_address(message: types.Message, state: FSMContext):
    data = await state.get_data()

    checkout_id = data["checkout_id"]

    try:
        resp = requests.get(
            f"{API_BASE}/api/checkout/{checkout_id}/",
            timeout=10
        )

        if resp.status_code != 200:
            await message.answer("❌ Checkout topilmadi yoki muddati tugagan")
            await state.finish()
            return

        checkout_data = resp.json()
        total_amount = checkout_data.get("total_amount")

        if not total_amount:
            await message.answer("❌ To'lov summasi aniqlanmadi")
            await state.finish()
            return

        amount = int(float(total_amount) * 100)

    except Exception:
        await message.answer("❌ Server xatosi")
        await state.finish()
        return

    # 🔐 TELEGRAM INVOICE
    await bot.send_invoice(
        chat_id=message.chat.id,
        title="Buyurtma to'lovi",
        description=(
            f"Ism: {data['full_name']}\n"
            f"Telefon: {data['phone']}\n"
            f"Manzil: {message.text}"
        ),
        payload=f"checkout_{checkout_id}",
        provider_token="371317599:TEST:1770105965005",
        currency="UZS",
        prices=[LabeledPrice("Buyurtma", amount)]
    )

    await state.finish()


# =========================================================
# PRE CHECKOUT
# =========================================================
@dp.pre_checkout_query_handler(lambda q: True)
async def pre_checkout(pre_checkout_q: types.PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_q.id, ok=True)


# =========================================================
# SUCCESSFUL PAYMENT
# =========================================================
@dp.message_handler(content_types=types.ContentType.SUCCESSFUL_PAYMENT)
async def successful_payment(message: types.Message):

    payload = message.successful_payment.invoice_payload
    checkout_id = payload.split("_")[1]

    # Agar xohlasangiz backendga success yuborish mumkin

    await message.answer("✅ To'lov muvaffaqiyatli amalga oshirildi!")


if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)
