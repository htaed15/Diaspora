from aiogram.fsm.state import State, StatesGroup


class AddForm(StatesGroup):
    name = State()
    category = State()
    city = State()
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
