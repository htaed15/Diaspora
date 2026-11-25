from aiogram.fsm.state import State, StatesGroup


class AddForm(StatesGroup):
    name = State()
    category = State()
    city = State()
    city_name = State()  # название, если выбран «Другой город»
    address = State()
    phone = State()
    links = State()
    languages = State()
    hours = State()
    description = State()
    photos = State()
    consent = State()
    preview = State()


class EditForm(StatesGroup):
    value = State()


class ReviewForm(StatesGroup):
    text = State()


class ModForm(StatesGroup):
    reason = State()  # админ пишет свою причину отказа


class RateForm(StatesGroup):
    text = State()  # человек дописывает слова к оценке, поставленной кнопкой
