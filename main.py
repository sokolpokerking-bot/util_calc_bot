import logging
from typing import Literal, Optional

from aiogram import Bot, Dispatcher, executor, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup

# ---------------- НАСТРОЙКИ ----------------

BOT_TOKEN = "7733457569:AAEk4TYVyUXR9dc0sWd_nSx3-PZgPKY0GaQ"

BASE_RATE = 20_000  # базовая ставка, руб.

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------- ТИПЫ ДАННЫХ ----------------

VehicleType = Literal["ev_hybrid_seq", "ice", "hybrid_other"]
AgeGroup = Literal["<=3", ">3"]

# ---------------- КОЭФФИЦИЕНТЫ ----------------
# Интервалы задаются как (min_kw, max_kw, coeff), оба конца включительно.
# Последний интервал – с max_kw = float("inf").

# 1. Последовательные гибриды и электромобили
# возраст: до 3 лет
EV_SEQ_AGE_LE_3 = [
    (0.0, 58.84, 0.17),
    (58.85, 73.55, 41.30),
    (73.56, 95.61, 54.90),
    (95.62, 117.68, 65.00),
    (117.69, 139.75, 77.00),
    (139.76, 161.81, 91.40),
    (161.82, 183.88, 108.30),
    (183.89, 205.94, 128.30),
    (205.95, 228.00, 152.00),
    (228.01, 250.07, 152.00),
    (250.08, 272.13, 152.00),
    (272.14, 294.20, 152.00),
    (294.21, 316.26, 152.00),
    (316.27, 338.33, 152.00),
    (338.34, 367.75, 152.00),
    (367.76, float("inf"), 152.00),
]

# возраст: старше 3 лет
EV_SEQ_AGE_GT_3 = [
    (0.0, 58.84, 0.26),
    (58.85, 73.55, 68.40),
    (73.56, 95.61, 79.70),
    (95.62, 117.68, 92.80),
    (117.69, 139.75, 108.10),
    (139.76, 161.81, 126.00),
    (161.82, 183.88, 146.80),
    (183.89, 205.94, 171.00),
    (205.95, 228.00, 199.20),
    (228.01, 250.07, 199.20),
    (250.08, 272.13, 199.20),
    (272.14, 294.20, 199.20),
    (294.21, 316.26, 199.20),
    (316.27, 338.33, 199.20),
    (338.34, 367.75, 199.20),
    (367.76, float("inf"), 199.20),
]

# 2. ТС с ДВС — объём до 1000 см³
ICE_LE_3_LT_1000 = [
    (0.0, 51.49, 0.17),
    (51.49, 73.55, 0.17),
    (73.56, 95.61, 0.17),
    (95.62, 117.68, 0.17),
    (117.69, 139.75, 12.80),
    (139.76, 161.81, 13.20),
    (161.82, 183.88, 13.50),
    (183.89, 205.94, 14.40),
    (205.95, 228.00, 14.40),
    (228.01, 250.07, 14.40),
    (250.08, 272.13, 14.40),
    (272.14, 294.20, 14.40),
    (294.21, 316.26, 14.40),
    (316.27, 338.33, 14.40),
    (338.34, 367.75, 14.40),
    (367.76, float("inf"), 14.40),
]

ICE_GT_3_LT_1000 = [
    (0.0, 51.49, 0.26),
    (51.49, 73.55, 0.26),
    (73.56, 95.61, 0.26),
    (95.62, 117.68, 0.26),
    (117.69, 139.75, 23.70),
    (139.76, 161.81, 24.40),
    (161.82, 183.88, 25.10),
    (183.89, 205.94, 25.10),
    (205.95, 228.00, 25.10),
    (228.01, 250.07, 25.10),
    (250.08, 272.13, 25.10),
    (272.14, 294.20, 25.10),
    (294.21, 316.26, 25.10),
    (316.27, 338.33, 25.10),
    (338.34, 367.75, 25.10),
    (367.76, float("inf"), 25.10),
]

# 3. ТС с ДВС — объём 1000–2000 см³
ICE_LE_3_1000_2000 = [
    (0.0, 51.48, 0.17),
    (51.49, 73.55, 0.17),
    (73.56, 95.61, 0.17),
    (95.62, 117.68, 0.17),
    (117.69, 139.75, 37.50),
    (139.76, 161.81, 39.70),
    (161.82, 183.88, 42.10),
    (183.89, 205.94, 47.60),
    (205.95, 228.00, 53.80),
    (228.01, 250.07, 60.80),
    (250.08, 272.13, 69.30),
    (272.14, 294.20, 79.00),
    (294.21, 316.26, 90.00),
    (316.27, 338.33, 102.70),
    (338.34, 367.75, 117.00),
    (367.76, float("inf"), 133.40),
]

ICE_GT_3_1000_2000 = [
    (0.0, 51.48, 0.26),
    (51.49, 73.55, 0.26),
    (73.56, 95.61, 0.26),
    (95.62, 117.68, 0.26),
    (117.69, 139.75, 62.20),
    (139.76, 161.81, 66.00),
    (161.82, 183.88, 69.90),
    (183.89, 205.94, 76.60),
    (205.95, 228.00, 83.80),
    (228.01, 250.07, 91.80),
    (250.08, 272.13, 100.50),
    (272.14, 294.20, 110.00),
    (294.21, 316.26, 120.50),
    (316.27, 338.33, 132.00),
    (338.34, 367.75, 144.50),
    (367.76, float("inf"), 158.20),
]

# 4. ТС с ДВС — объём 2000–3000 см³
ICE_LE_3_2000_3000 = [
    (0.0, 51.48, 0.17),
    (51.49, 73.55, 0.17),
    (73.56, 95.61, 0.17),
    (95.62, 117.68, 0.17),
    (117.69, 139.75, 96.11),
    (139.76, 161.81, 98.50),
    (161.82, 183.88, 100.10),
    (183.89, 205.94, 105.00),
    (205.95, 228.00, 109.20),
    (228.01, 250.07, 113.60),
    (250.08, 272.13, 118.10),
    (272.14, 294.20, 122.90),
    (294.21, 316.26, 127.80),
    (316.27, 338.33, 132.90),
    (338.34, 367.75, 138.20),
    (367.76, float("inf"), 143.70),
]

ICE_GT_3_2000_3000 = [
    (0.0, 51.48, 0.26),
    (51.49, 73.55, 0.26),
    (73.56, 95.61, 0.26),
    (95.62, 117.68, 0.26),
    (117.69, 139.75, 144.00),
    (139.76, 161.81, 145.90),
    (161.82, 183.88, 148.00),
    (183.89, 205.94, 152.50),
    (205.95, 228.00, 157.10),
    (228.01, 250.07, 161.40),
    (250.08, 272.13, 165.90),
    (272.14, 294.20, 170.60),
    (294.21, 316.26, 175.40),
    (316.27, 338.33, 180.30),
    (338.34, 367.75, 185.30),
    (367.76, float("inf"), 190.50),
]

# 5. ТС с ДВС — объём 3000–3500 см³
ICE_LE_3_3000_3500 = [
    (0.0, 51.48, 107.67),
    (51.49, 73.55, 107.67),
    (73.56, 95.61, 107.67),
    (95.62, 117.68, 107.67),
    (117.69, 139.75, 109.80),
    (139.76, 161.81, 112.00),
    (161.82, 183.88, 114.30),
    (183.89, 205.94, 117.10),
    (205.95, 228.00, 120.00),
    (228.01, 250.07, 126.60),
    (250.08, 272.13, 133.60),
    (272.14, 294.20, 141.00),
    (294.21, 316.26, 148.70),
    (316.27, 338.33, 156.90),
    (338.34, 367.75, 165.50),
    (367.76, float("inf"), 174.60),
]

ICE_GT_3_3000_3500 = [
    (0.0, 51.48, 164.84),
    (51.49, 73.55, 164.84),
    (73.56, 95.61, 164.84),
    (95.62, 117.68, 164.84),
    (117.69, 139.75, 166.70),
    (139.76, 161.81, 168.50),
    (161.82, 183.88, 170.30),
    (183.89, 205.94, 172.70),
    (205.95, 228.00, 177.00),
    (228.01, 250.07, 181.50),
    (250.08, 272.13, 186.90),
    (272.14, 294.20, 192.50),
    (294.21, 316.26, 198.30),
    (316.27, 338.33, 204.20),
    (338.34, 367.75, 210.40),
    (367.76, float("inf"), 216.70),
]

# 6. ТС с ДВС — объём свыше 3500 см³
ICE_LE_3_GT_3500 = [
    (0.0, 51.48, 137.11),
    (51.49, 73.55, 137.11),
    (73.56, 95.61, 137.11),
    (95.62, 117.68, 137.11),
    (117.69, 139.75, 139.40),
    (139.76, 161.81, 141.80),
    (161.82, 183.88, 144.20),
    (183.89, 205.94, 147.10),
    (205.95, 228.00, 150.00),
    (228.01, 250.07, 155.30),
    (250.08, 272.13, 160.73),
    (272.14, 294.20, 166.40),
    (294.21, 316.26, 172.20),
    (316.27, 338.33, 178.20),
    (338.34, 367.75, 184.40),
    (367.76, float("inf"), 190.90),
]

ICE_GT_3_GT_3500 = [
    (0.0, 51.48, 180.24),
    (51.49, 73.55, 180.24),
    (73.56, 95.61, 180.24),
    (95.62, 117.68, 180.24),
    (117.69, 139.75, 182.90),
    (139.76, 161.81, 185.70),
    (161.82, 183.88, 188.50),
    (183.89, 205.94, 192.80),
    (205.95, 228.00, 197.20),
    (228.01, 250.07, 208.00),
    (250.08, 272.13, 219.50),
    (272.14, 294.20, 231.60),
    (294.21, 316.26, 244.30),
    (316.27, 338.33, 257.80),
    (338.34, 367.75, 272.00),
    (367.76, float("inf"), 286.90),
]


def find_coeff(power_kw: float, table: list[tuple[float, float, float]]) -> Optional[float]:
    for min_kw, max_kw, coeff in table:
        if min_kw <= power_kw <= max_kw:
            return coeff
    return None


def calc_ev_seq(age: AgeGroup, power_kw: float) -> float:
    table = EV_SEQ_AGE_LE_3 if age == "<=3" else EV_SEQ_AGE_GT_3
    coeff = find_coeff(power_kw, table)
    if coeff is None:
        raise ValueError("Не найден коэффициент для заданной мощности")
    return BASE_RATE * coeff


def calc_ice(age: AgeGroup, vol_group: str, power_kw: float) -> float:
    """
    Расчёт для ТС с ДВС (и иных гибридов, т.к. у них те же коэффициенты).
    vol_group: '<1000', '1000-2000', '2000-3000', '3000-3500', '>3500'
    """
    if vol_group == "<1000":
        table = ICE_LE_3_LT_1000 if age == "<=3" else ICE_GT_3_LT_1000
    elif vol_group == "1000-2000":
        table = ICE_LE_3_1000_2000 if age == "<=3" else ICE_GT_3_1000_2000
    elif vol_group == "2000-3000":
        table = ICE_LE_3_2000_3000 if age == "<=3" else ICE_GT_3_2000_3000
    elif vol_group == "3000-3500":
        table = ICE_LE_3_3000_3500 if age == "<=3" else ICE_GT_3_3000_3500
    elif vol_group == ">3500":
        table = ICE_LE_3_GT_3500 if age == "<=3" else ICE_GT_3_GT_3500
    else:
        raise ValueError(f"Неизвестная группа объёма: {vol_group}")

    coeff = find_coeff(power_kw, table)
    if coeff is None:
        raise ValueError("Не найден коэффициент для заданной мощности")
    return BASE_RATE * coeff


# ---------------- СОСТОЯНИЯ ----------------

class CalcForm(StatesGroup):
    waiting_for_vehicle_type = State()
    waiting_for_age = State()
    waiting_for_engine_volume_group = State()
    waiting_for_power = State()


# ---------------- ИНИЦИАЛИЗАЦИЯ БОТА ----------------

storage = MemoryStorage()
bot = Bot(token=BOT_TOKEN, parse_mode=types.ParseMode.HTML)
dp = Dispatcher(bot, storage=storage)


# ---------------- ОБРАБОТЧИКИ ----------------

@dp.message_handler(commands=["start"])
async def cmd_start(message: types.Message, state: FSMContext):
    await state.finish()
    await message.answer(
        "Привет! Я бот для расчёта утилизационного сбора.\n\n"
        "Используйте команду /calc для начала расчёта.\n"
        "Команда /cancel — отменить расчёт."
    )


@dp.message_handler(commands=["cancel"], state="*")
async def cmd_cancel(message: types.Message, state: FSMContext):
    await state.finish()
    await message.answer("Расчёт отменён. Можете начать заново с /calc.")


@dp.message_handler(commands=["calc"])
async def cmd_calc(message: types.Message, state: FSMContext):
    await state.finish()
    await CalcForm.waiting_for_vehicle_type.set()

    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add("Последовательный гибрид / Электромобиль")
    kb.add("ТС с ДВС")
    kb.add("Иной гибрид")

    await message.answer(
        "Выберите тип транспортного средства:",
        reply_markup=kb
    )


@dp.message_handler(state=CalcForm.waiting_for_vehicle_type)
async def process_vehicle_type(message: types.Message, state: FSMContext):
    text = message.text.strip().lower()

    if "последователь" in text or "электромоб" in text:
        v_type: VehicleType = "ev_hybrid_seq"
    elif "ддвс" in text or "двс" in text or "с двс" in text:
        v_type = "ice"
    elif "иной" in text or "гибрид" in text:
        v_type = "hybrid_other"
    else:
        await message.answer(
            "Не удалось определить тип ТС.\n"
            "Пожалуйста, выберите одну из кнопок:\n"
            "— Последовательный гибрид / Электромобиль\n"
            "— ТС с ДВС\n"
            "— Иной гибрид"
        )
        return

    await state.update_data(vehicle_type=v_type)

    # Спрашиваем возраст
    await CalcForm.waiting_for_age.set()
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add("До 3 лет", "Старше 3 лет")

    await message.answer("Укажите возраст ТС:", reply_markup=kb)


@dp.message_handler(state=CalcForm.waiting_for_age)
async def process_age(message: types.Message, state: FSMContext):
    text = message.text.strip().lower()

    if "до 3" in text or "до тр" in text:
        age: AgeGroup = "<=3"
    elif "старше" in text or ">3" in text or "более" in text:
        age = ">3"
    else:
        await message.answer("Пожалуйста, выберите: «До 3 лет» или «Старше 3 лет».")
        return

    await state.update_data(age=age)

    data = await state.get_data()
    v_type: VehicleType = data["vehicle_type"]

    if v_type == "ev_hybrid_seq":
        # Для электромобилей/последовательных гибридов сразу спрашиваем мощность электродвигателей
        await CalcForm.waiting_for_power.set()
        await message.answer(
            "Введите суммарную 30-минутную мощность электродвигателей в кВт "
            "(например: 58.8):",
            reply_markup=types.ReplyKeyboardRemove(),
        )
    else:
        # Для ТС с ДВС и иных гибридов — сначала объём ДВС
        await CalcForm.waiting_for_engine_volume_group.set()
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        kb.add("До 1000 см³")
        kb.add("1000–2000 см³")
        kb.add("2000–3000 см³")
        kb.add("3000–3500 см³")
        kb.add("Свыше 3500 см³")
        await message.answer(
            "Выберите объём ДВС (см³):",
            reply_markup=kb,
        )


@dp.message_handler(state=CalcForm.waiting_for_engine_volume_group)
async def process_engine_volume_group(message: types.Message, state: FSMContext):
    text = message.text.strip().lower()

    if "до 1000" in text or ("1000" in text and "до" in text):
        vol_group = "<1000"
        vol_desc = "до 1000 см³"
    elif "1000" in text and "2000" in text:
        vol_group = "1000-2000"
        vol_desc = "от 1000 до 2000 см³"
    elif "2000" in text and "3000" in text:
        vol_group = "2000-3000"
        vol_desc = "от 2000 до 3000 см³"
    elif "3000" in text and "3500" in text:
        vol_group = "3000-3500"
        vol_desc = "от 3000 до 3500 см³"
    elif "свыше" in text or ">3500" in text or "3500" in text:
        vol_group = ">3500"
        vol_desc = "свыше 3500 см³"
    else:
        await message.answer(
            "Пожалуйста, выберите один из вариантов объёма двигателя с кнопок."
        )
        return

    await state.update_data(engine_volume_group=vol_group, engine_volume_desc=vol_desc)

    # Спрашиваем мощность (для ДВС или для суммарной мощности гибрида)
    await CalcForm.waiting_for_power.set()
    await message.answer(
        "Введите мощность ДВС (или суммарную мощность для гибрида) в кВт "
        "(например: 120.5):",
        reply_markup=types.ReplyKeyboardRemove(),
    )


@dp.message_handler(state=CalcForm.waiting_for_power)
async def process_power(message: types.Message, state: FSMContext):
    text = message.text.replace(",", ".").strip()
    try:
        power_kw = float(text)
        if power_kw <= 0:
            raise ValueError
    except ValueError:
        await message.answer(
            "Некорректное значение мощности. Введите положительное число, например: 58.8"
        )
        return

    data = await state.get_data()
    v_type: VehicleType = data["vehicle_type"]
    age: AgeGroup = data["age"]

    try:
        if v_type == "ev_hybrid_seq":
            fee = calc_ev_seq(age, power_kw)
            description = (
                "Тип ТС: <b>Последовательный гибрид / Электромобиль</b>\n"
                f"Возраст: <b>{'до 3 лет' if age == '<=3' else 'старше 3 лет'}</b>\n"
                f"Суммарная 30-минутная мощность электродвигателей: <b>{power_kw:.1f} кВт</b>\n"
            )
        else:
            vol_group = data.get("engine_volume_group")
            vol_desc = data.get("engine_volume_desc", "")
            fee = calc_ice(age, vol_group, power_kw)
            if v_type == "ice":
                ts_name = "ТС с ДВС"
            else:
                ts_name = "Иной гибрид (расчёт по коэффициентам как для ДВС)"

            description = (
                f"Тип ТС: <b>{ts_name}</b>\n"
                f"Возраст: <b>{'до 3 лет' if age == '<=3' else 'старше 3 лет'}</b>\n"
                f"Объём ДВС: <b>{vol_desc}</b>\n"
                f"Мощность: <b>{power_kw:.1f} кВт</b>\n"
            )
    except ValueError as e:
        await state.finish()
        await message.answer(f"Ошибка при расчёте: {e}")
        return

    await state.finish()

    await message.answer(
        "Результат расчёта утилизационного сбора:\n\n"
        f"{description}\n"
        f"Базовая ставка: <b>{BASE_RATE:,.0f} ₽</b>\n"
        f"Утилизационный сбор: <b>{fee:,.2f} ₽</b>".replace(",", " ")
    )


@dp.message_handler()
async def fallback_handler(message: types.Message):
    await message.answer(
        "Я бот для расчёта утилизационного сбора.\n"
        "Используйте команду /calc для начала расчёта или /start."
    )


# ---------------- ЗАПУСК ----------------

if __name__ == "__main__":
    if not BOT_TOKEN or BOT_TOKEN == "ВАШ_ТОКЕН_ОТ_BotFather":
        raise RuntimeError("Сначала укажите токен бота в переменной BOT_TOKEN в main.py")

    logger.info("Запускаем бота для расчёта утилизационного сбора...")
    executor.start_polling(dp, skip_updates=True)