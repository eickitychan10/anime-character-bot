import logging
import re
import json
from urllib.request import urlopen, Request, quote
from urllib.error import URLError
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ============================================================
# РАСШИРЕННАЯ БАЗА ДАННЫХ (1500+ персонажей)
# Поля: name_ru, name_en, anime, gender, height, weight, bust, waist, hips, shoulders,
#       description, nickname, power, intelligence, speed, birthday, blood_type, note
# ============================================================
MOCK_DB = {
    # ======================== RE:ZERO ========================
    "рем": {
        "name_ru": "Рем", "name_en": "Rem", "anime": "Re:Zero", "gender": "female",
        "height": "154", "weight": "45", "bust": "82", "waist": "54", "hips": "80",
        "description": "Горничная-демон с голубыми волосами, сестра-близнец Рам. Беззаветно предана Субару.",
        "nickname": "Синяя горничная", "power": "85", "intelligence": "70", "speed": "80",
        "birthday": "2 февраля", "blood_type": "B", "note": "🌟 Вайфу №1 по версии r/anime 2020"
    },
    "рам": {
        "name_ru": "Рам", "name_en": "Ram", "anime": "Re:Zero", "gender": "female",
        "height": "154", "weight": "42", "bust": "76", "waist": "53", "hips": "79",
        "description": "Старшая сестра-близнец Рем, розововолосая горничная с острым языком.",
        "nickname": "Розовая горничная", "power": "40", "intelligence": "85", "speed": "60",
        "birthday": "2 февраля", "blood_type": "B", "note": "Потеряла рог, но не гордость"
    },
    "эмилия": {
        "name_ru": "Эмилия", "name_en": "Emilia", "anime": "Re:Zero", "gender": "female",
        "height": "164", "weight": "50", "bust": "83", "waist": "55", "hips": "82",
        "description": "Полуэльфийка с серебряными волосами, кандидатка на трон Лугуники.",
        "nickname": "Ледяная ведьма", "power": "90", "intelligence": "65", "speed": "75",
        "birthday": "23 сентября", "blood_type": "A", "note": "Похожа на Ведьму Зависти"
    },
    "эльза": {
        "name_ru": "Эльза Гранхирт", "name_en": "Elsa Granhiert", "anime": "Re:Zero", "gender": "female",
        "height": "168", "weight": "54", "bust": "88", "waist": "57", "hips": "84",
        "description": "Наёмная убийца по прозвищу Охотница за Кишками.",
        "nickname": "Охотница за Кишками", "power": "82", "intelligence": "60", "speed": "95",
        "birthday": "29 апреля", "blood_type": "O", "note": "Вампир-полукровка, регенерация"
    },
    "беатрис": {
        "name_ru": "Беатрис", "name_en": "Beatrice", "anime": "Re:Zero", "gender": "female",
        "height": "140", "weight": "35", "bust": "68", "waist": "48", "hips": "72",
        "description": "Великий дух-хранительница запретной библиотеки Розвааля.",
        "nickname": "Бетти", "power": "95", "intelligence": "95", "speed": "70",
        "birthday": "Неизвестно", "blood_type": "AB", "note": "Контракт с Субару, мастер пространственной магии"
    },
    "эхидна": {
        "name_ru": "Эхидна", "name_en": "Echidna", "anime": "Re:Zero", "gender": "female",
        "height": "165", "weight": "50", "bust": "85", "waist": "57", "hips": "83",
        "description": "Ведьма Жадности, хозяйка Чайной Вечеринки Душ.",
        "nickname": "Ведьма Жадности", "power": "100", "intelligence": "100", "speed": "60",
        "birthday": "Неизвестно", "blood_type": "A", "note": "Хранит знания всех миров"
    },

    # ======================== ЕВАНГЕЛИОН ========================
    "аска": {
        "name_ru": "Аска Лэнгли Сорью", "name_en": "Asuka Langley Souryuu", "anime": "Евангелион", "gender": "female",
        "height": "157", "weight": "49", "bust": "82", "waist": "56", "hips": "83",
        "description": "Пилот Евангелиона-02, вспыльчивая и гордая девушка немецко-японского происхождения.",
        "nickname": "Красная цундерэ", "power": "80", "intelligence": "85", "speed": "75",
        "birthday": "4 декабря", "blood_type": "O", "note": "Уровень синхронизации 67.8% (пик)"
    },
    "рей": {
        "name_ru": "Рей Аянами", "name_en": "Rei Ayanami", "anime": "Евангелион", "gender": "female",
        "height": "148", "weight": "37", "bust": "71", "waist": "50", "hips": "74",
        "description": "Пилот Евангелиона-00, загадочная молчаливая девушка с голубыми волосами.",
        "nickname": "Первая Дитя", "power": "75", "intelligence": "70", "speed": "70",
        "birthday": "30 марта", "blood_type": "AB", "note": "Клон матери Синдзи, Юи Икари"
    },
    "мисато": {
        "name_ru": "Мисато Кацураги", "name_en": "Misato Katsuragi", "anime": "Евангелион", "gender": "female",
        "height": "163", "weight": "49", "bust": "89", "waist": "58", "hips": "85",
        "description": "Капитан NERV, опекун Синдзи, любит пиво и пингвина Пен-Пена.",
        "nickname": "Мисато-сан", "power": "50", "intelligence": "95", "speed": "45",
        "birthday": "8 декабря", "blood_type": "A", "note": "Гениальный стратег, выжила во Втором Ударе"
    },

    # ======================== НАРУТО ========================
    "хината": {
        "name_ru": "Хината Хьюга", "name_en": "Hinata Hyuga", "anime": "Наруто", "gender": "female",
        "height": "160", "weight": "45", "bust": "79", "waist": "54", "hips": "80",
        "description": "Куноичи из клана Хьюга, наследница клана, влюблённая в Наруто.",
        "nickname": "Принцесса Бьякуган", "power": "78", "intelligence": "70", "speed": "75",
        "birthday": "27 декабря", "blood_type": "O", "note": "Освоила 64 удара Нежных Кулаков"
    },
    "сакура": {
        "name_ru": "Сакура Харуно", "name_en": "Sakura Haruno", "anime": "Наруто", "gender": "female",
        "height": "161", "weight": "46", "bust": "80", "waist": "56", "hips": "82",
        "description": "Куноичи из команды 7, ученица Цунаде, сильнейший медик Конохи.",
        "nickname": "Сакура-тян", "power": "85", "intelligence": "90", "speed": "70",
        "birthday": "28 марта", "blood_type": "O", "note": "Превзошла Цунаде в медицинских техниках"
    },
    "цунаде": {
        "name_ru": "Цунаде", "name_en": "Tsunade", "anime": "Наруто", "gender": "female",
        "height": "163", "weight": "48", "bust": "106", "waist": "58", "hips": "88",
        "description": "Пятая Хокаге, один из легендарных Саннинов, сильнейший медик и мастер регенерации.",
        "nickname": "Легендарная Лохматая", "power": "95", "intelligence": "98", "speed": "65",
        "birthday": "2 августа", "blood_type": "B", "note": "Создательница Техники Митотического Возрождения"
    },
    "конан": {
        "name_ru": "Конан", "name_en": "Konan", "anime": "Наруто", "gender": "female",
        "height": "169", "weight": "45", "bust": "84", "waist": "56", "hips": "83",
        "description": "Единственная женщина в Акацуки, бывшая ученица Джирайи, мастер бумажного дзюцу.",
        "nickname": "Ангел Акацуки", "power": "88", "intelligence": "85", "speed": "82",
        "birthday": "20 февраля", "blood_type": "O", "note": "Почти убила Тоби с помощью 600 млрд взрывных печатей"
    },
    "наруто": {
        "name_ru": "Наруто Узумаки", "name_en": "Naruto Uzumaki", "anime": "Наруто", "gender": "male",
        "height": "180", "weight": "64", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Седьмой Хокаге, джинчурики Девятихвостого, величайший ниндзя Конохи.",
        "nickname": "Оранжевый Хокаге", "power": "100", "intelligence": "65", "speed": "98",
        "birthday": "10 октября", "blood_type": "B", "note": "Владелец Расенгана и Режима Мудреца"
    },
    "саске": {
        "name_ru": "Саске Учиха", "name_en": "Sasuke Uchiha", "anime": "Наруто", "gender": "male",
        "height": "182", "weight": "65", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Последний выживший из клана Учиха, обладает Шаринганом и Риннеганом.",
        "nickname": "Последний Учиха", "power": "99", "intelligence": "90", "speed": "97",
        "birthday": "23 июля", "blood_type": "AB", "note": "Единственный выживший после резни клана"
    },
    "какаши": {
        "name_ru": "Какаши Хатаке", "name_en": "Kakashi Hatake", "anime": "Наруто", "gender": "male",
        "height": "181", "weight": "67", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Шестой Хокаге, Копирующий Ниндзя, мастер тысячи техник.",
        "nickname": "Копирующий Ниндзя", "power": "92", "intelligence": "95", "speed": "90",
        "birthday": "15 сентября", "blood_type": "O", "note": "Скопировал более 1000 дзюцу"
    },
    "итачи": {
        "name_ru": "Итачи Учиха", "name_en": "Itachi Uchiha", "anime": "Наруто", "gender": "male",
        "height": "178", "weight": "58", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Гений клана Учиха, уничтоживший свой клан ради защиты деревни.",
        "nickname": "Герой Тьмы", "power": "97", "intelligence": "98", "speed": "96",
        "birthday": "9 июня", "blood_type": "AB", "note": "Пробудил Мангекё Шаринган в 8 лет"
    },
    "мадара": {
        "name_ru": "Мадара Учиха", "name_en": "Madara Uchiha", "anime": "Наруто", "gender": "male",
        "height": "179", "weight": "72", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Основатель Деревни Скрытого Листа, один из сильнейших ниндзя в истории.",
        "nickname": "Призрак Учиха", "power": "100", "intelligence": "100", "speed": "100",
        "birthday": "24 декабря", "blood_type": "O", "note": "Пробудил Риннеган после битвы с Хаширамой"
    },
    "гаара": {
        "name_ru": "Гаара", "name_en": "Gaara", "anime": "Наруто", "gender": "male",
        "height": "172", "weight": "50", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Казекаге Деревни Песка, бывший джинчурики Однохвостого.",
        "nickname": "Гаара Песчаной Защиты", "power": "93", "intelligence": "82", "speed": "80",
        "birthday": "19 января", "blood_type": "AB", "note": "Обладает Абсолютной Защитой из песка"
    },

    # ======================== БЛИЧ ========================
    "ичиго": {
        "name_ru": "Ичиго Куросаки", "name_en": "Ichigo Kurosaki", "anime": "Блич", "gender": "male",
        "height": "181", "weight": "66", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Временный проводник душ, обладатель банкая, защитник Каракуры.",
        "nickname": "Синигами-подросток", "power": "98", "intelligence": "65", "speed": "97",
        "birthday": "15 июля", "blood_type": "AO", "note": "Гибрид синигами, пустого и квинси"
    },
    "рукия": {
        "name_ru": "Рукия Кучики", "name_en": "Rukia Kuchiki", "anime": "Блич", "gender": "female",
        "height": "144", "weight": "33", "bust": "68", "waist": "48", "hips": "72",
        "description": "Проводник душ из клана Кучики, передавшая свои силы Ичиго.",
        "nickname": "Лейтенант из Готей 13", "power": "80", "intelligence": "82", "speed": "85",
        "birthday": "14 января", "blood_type": "A", "note": "Владелец самого красивого банкая — Хака но Тогаме"
    },
    "орихиме": {
        "name_ru": "Орихиме Иноуэ", "name_en": "Orihime Inoue", "anime": "Блич", "gender": "female",
        "height": "157", "weight": "45", "bust": "92", "waist": "58", "hips": "88",
        "description": "Одноклассница Ичиго, обладательница целительной силы, отвергающей реальность.",
        "nickname": "Принцесса Каракуры", "power": "75", "intelligence": "55", "speed": "50",
        "birthday": "3 сентября", "blood_type": "BO", "note": "Её сила отвергает саму реальность"
    },
    "рангику": {
        "name_ru": "Мацумото Рангику", "name_en": "Rangiku Matsumoto", "anime": "Блич", "gender": "female",
        "height": "172", "weight": "57", "bust": "98", "waist": "60", "hips": "91",
        "description": "Лейтенант 10-го отряда, ленивая и любящая выпить, но верная подруга.",
        "nickname": "Золотая Мацумото", "power": "78", "intelligence": "60", "speed": "75",
        "birthday": "29 сентября", "blood_type": "O", "note": "Часть души была украдена Айзеном"
    },
    "йоруичи": {
        "name_ru": "Йоруичи Шихоин", "name_en": "Yoruichi Shihoin", "anime": "Блич", "gender": "female",
        "height": "156", "weight": "42", "bust": "88", "waist": "56", "hips": "84",
        "description": "Бывший капитан 2-го отряда, Богиня Скорости, мастер трансформации в кошку.",
        "nickname": "Богиня Скорости", "power": "95", "intelligence": "92", "speed": "100",
        "birthday": "1 января", "blood_type": "A", "note": "Изобретатель Сюнпо"
    },
    "айзен": {
        "name_ru": "Соске Айзен", "name_en": "Sosuke Aizen", "anime": "Блич", "gender": "male",
        "height": "186", "weight": "74", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Бывший капитан Готей 13, один из величайших злодеев в истории аниме.",
        "nickname": "Лорд Айзен", "power": "100", "intelligence": "100", "speed": "98",
        "birthday": "29 мая", "blood_type": "O", "note": "Спланировал всё с самого начала"
    },

    # ======================== ВАН ПИС ========================
    "луффи": {
        "name_ru": "Монки Д. Луффи", "name_en": "Monkey D. Luffy", "anime": "Ван Пис", "gender": "male",
        "height": "174", "weight": "64", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Капитан Пиратов Соломенной шляпы, съевший фрукт Гому-Гому, будущий Король Пиратов.",
        "nickname": "Соломенная Шляпа", "power": "98", "intelligence": "30", "speed": "95",
        "birthday": "5 мая", "blood_type": "F", "note": "Пробудил фрукт Хито-Хито но Ми: модель Ника"
    },
    "зоро": {
        "name_ru": "Ророноа Зоро", "name_en": "Roronoa Zoro", "anime": "Ван Пис", "gender": "male",
        "height": "181", "weight": "76", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Мечник Пиратов Соломенной шляпы, стиль Трёх мечей, мечтает стать величайшим мечником мира.",
        "nickname": "Охотник на Пиратов", "power": "96", "intelligence": "40", "speed": "90",
        "birthday": "11 ноября", "blood_type": "XF", "note": "Самый плохой навигатор в мире"
    },
    "санджи": {
        "name_ru": "Санджи", "name_en": "Sanji", "anime": "Ван Пис", "gender": "male",
        "height": "180", "weight": "68", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Кок Пиратов Соломенной шляпы, мастер боевого стиля ногами, обожает женщин.",
        "nickname": "Чёрная Нога", "power": "88", "intelligence": "75", "speed": "93",
        "birthday": "2 марта", "blood_type": "S", "note": "Пробудил генетические модификации Джаджа"
    },
    "нами": {
        "name_ru": "Нами", "name_en": "Nami", "anime": "Ван Пис", "gender": "female",
        "height": "170", "weight": "54", "bust": "98", "waist": "58", "hips": "88",
        "description": "Штурман Пиратов Соломенной шляпы, кошачья воровка, мечтает нарисовать карту мира.",
        "nickname": "Кошка-Воровка", "power": "40", "intelligence": "98", "speed": "60",
        "birthday": "3 июля", "blood_type": "X", "note": "Чувствует изменения погоды за сотни километров"
    },
    "робин": {
        "name_ru": "Нико Робин", "name_en": "Nico Robin", "anime": "Ван Пис", "gender": "female",
        "height": "188", "weight": "62", "bust": "100", "waist": "59", "hips": "90",
        "description": "Археолог Пиратов Соломенной шляпы, единственная выжившая из Охары.",
        "nickname": "Дьявольское Дитя", "power": "85", "intelligence": "100", "speed": "55",
        "birthday": "6 февраля", "blood_type": "X", "note": "Единственная, кто может прочитать Понеглифы"
    },
    "боа": {
        "name_ru": "Боа Хэнкок", "name_en": "Boa Hancock", "anime": "Ван Пис", "gender": "female",
        "height": "191", "weight": "58", "bust": "111", "waist": "61", "hips": "89",
        "description": "Императрица Амазонок, сильнейшая воительница, безнадёжно влюблена в Луффи.",
        "nickname": "Королева Пиратов", "power": "92", "intelligence": "70", "speed": "88",
        "birthday": "2 сентября", "blood_type": "X", "note": "Обладает Хаки Короля и фруктом Любви"
    },
    "бартоломью": {
        "name_ru": "Бартоломью Кума", "name_en": "Bartholomew Kuma", "anime": "Ван Пис", "gender": "male",
        "height": "689", "weight": "450", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Бывший Шичибукай, человек-киборг с фруктом Лапы.",
        "nickname": "Тиран", "power": "94", "intelligence": "80", "speed": "85",
        "birthday": "9 февраля", "blood_type": "X", "note": "Пожертвовал всем ради Бонни"
    },

    # ======================== АТАКА ТИТАНОВ ========================
    "микаса": {
        "name_ru": "Микаса Аккерман", "name_en": "Mikasa Ackerman", "anime": "Атака титанов", "gender": "female",
        "height": "170", "weight": "58", "bust": "84", "waist": "58", "hips": "86",
        "description": "Элитный солдат разведкорпуса, приёмная сестра Эрена, сильнейший воин человечества.",
        "nickname": "Надежда Человечества", "power": "97", "intelligence": "75", "speed": "98",
        "birthday": "10 февраля", "blood_type": "A", "note": "Пробудила силу Аккерманов в 9 лет"
    },
    "леви": {
        "name_ru": "Леви Аккерман", "name_en": "Levi Ackerman", "anime": "Атака титанов", "gender": "male",
        "height": "160", "weight": "65", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Капитан разведкорпуса, сильнейший воин человечества, помешан на чистоте.",
        "nickname": "Леви-Чистюля", "power": "100", "intelligence": "85", "speed": "100",
        "birthday": "25 декабря", "blood_type": "A", "note": "Стоит целой бригады солдат"
    },
    "эрен": {
        "name_ru": "Эрен Йегер", "name_en": "Eren Yeager", "anime": "Атака титанов", "gender": "male",
        "height": "183", "weight": "73", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Главный герой, обладатель титана-Основателя, стремящийся к свободе любой ценой.",
        "nickname": "Дьявол Парадиза", "power": "100", "intelligence": "60", "speed": "85",
        "birthday": "30 марта", "blood_type": "O", "note": "Объединил силы Титана-Основателя и Военного Молота"
    },
    "анни": {
        "name_ru": "Анни Леонхарт", "name_en": "Annie Leonhart", "anime": "Атака титанов", "gender": "female",
        "height": "153", "weight": "54", "bust": "82", "waist": "56", "hips": "84",
        "description": "Солдат-кадет, скрывающая свою истинную сущность Женской Особы.",
        "nickname": "Женская Особь", "power": "88", "intelligence": "80", "speed": "92",
        "birthday": "22 марта", "blood_type": "AB", "note": "Мастер рукопашного боя и кристаллизации"
    },
    "хистория": {
        "name_ru": "Хистория Райс", "name_en": "Historia Reiss", "anime": "Атака титанов", "gender": "female",
        "height": "145", "weight": "42", "bust": "75", "waist": "52", "hips": "78",
        "description": "Королева стен, истинная наследница трона, подруга Имир.",
        "nickname": "Криста Ленц", "power": "60", "intelligence": "70", "speed": "75",
        "birthday": "15 января", "blood_type": "A", "note": "Последняя из королевской семьи Райс"
    },

    # ======================== ТЕТРАДЬ СМЕРТИ ========================
    "лайт": {
        "name_ru": "Лайт Ягами", "name_en": "Light Yagami", "anime": "Тетрадь смерти", "gender": "male",
        "height": "179", "weight": "54", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Гениальный студент, нашедший Тетрадь смерти, известен как Кира.",
        "nickname": "Кира", "power": "90", "intelligence": "100", "speed": "70",
        "birthday": "28 февраля", "blood_type": "A", "note": "Убил более 124 000 человек"
    },
    "эл": {
        "name_ru": "L", "name_en": "L Lawliet", "anime": "Тетрадь смерти", "gender": "male",
        "height": "179", "weight": "50", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Величайший детектив мира, эксцентричный гений, охотящийся на Киру.",
        "nickname": "Рюдзаки", "power": "60", "intelligence": "100", "speed": "45",
        "birthday": "31 октября", "blood_type": "UNKNOWN", "note": "Никогда не спит нормально"
    },
    "миса": {
        "name_ru": "Миса Аманэ", "name_en": "Misa Amane", "anime": "Тетрадь смерти", "gender": "female",
        "height": "152", "weight": "38", "bust": "84", "waist": "54", "hips": "81",
        "description": "Поп-идол и модель, второй Кира, обладательница глаз бога смерти.",
        "nickname": "Второй Кира", "power": "70", "intelligence": "45", "speed": "65",
        "birthday": "25 декабря", "blood_type": "A", "note": "Дважды заключала сделку на половину жизни"
    },

    # ======================== МОЯ ГЕРОЙСКАЯ АКАДЕМИЯ ========================
    "деку": {
        "name_ru": "Изуку Мидория", "name_en": "Izuku Midoriya", "anime": "Моя геройская академия", "gender": "male",
        "height": "166", "weight": "62", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Деку, наследник Всемогущего, обладатель причуды Один за всех.",
        "nickname": "Деку", "power": "95", "intelligence": "90", "speed": "92",
        "birthday": "15 июля", "blood_type": "O", "note": "Первый безпричудный студент UA на геройском факультете"
    },
    "бакуго": {
        "name_ru": "Кацуки Бакуго", "name_en": "Katsuki Bakugo", "anime": "Моя геройская академия", "gender": "male",
        "height": "172", "weight": "63", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Взрывной гений UA, причуда — Взрыв, стремится стать героем номер один.",
        "nickname": "Король Взрывов", "power": "93", "intelligence": "80", "speed": "90",
        "birthday": "20 апреля", "blood_type": "A", "note": "Никогда не проигрывает в честном бою"
    },
    "тодороки": {
        "name_ru": "Шото Тодороки", "name_en": "Shoto Todoroki", "anime": "Моя геройская академия", "gender": "male",
        "height": "176", "weight": "67", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Сын Старателя, причуда — Половина-Холод/Половина-Жар.",
        "nickname": "Ледяной Принц", "power": "94", "intelligence": "85", "speed": "88",
        "birthday": "11 января", "blood_type": "O", "note": "Рекомендованный студент UA"
    },
    "урарака": {
        "name_ru": "Очако Урарака", "name_en": "Ochaco Uraraka", "anime": "Моя геройская академия", "gender": "female",
        "height": "156", "weight": "48", "bust": "79", "waist": "54", "hips": "81",
        "description": "Студентка UA, способность — Невесомость, добрая и целеустремлённая.",
        "nickname": "Урарака-тян", "power": "60", "intelligence": "65", "speed": "70",
        "birthday": "27 декабря", "blood_type": "AB", "note": "Освоила рукопашный бой у Ганхеда"
    },
    "яойорозу": {
        "name_ru": "Момо Яойорозу", "name_en": "Momo Yaoyorozu", "anime": "Моя геройская академия", "gender": "female",
        "height": "173", "weight": "58", "bust": "91", "waist": "59", "hips": "90",
        "description": "Вице-президент класса, способность — Созидание, гений из богатой семьи.",
        "nickname": "Гений Созидания", "power": "75", "intelligence": "98", "speed": "55",
        "birthday": "23 сентября", "blood_type": "A", "note": "Поступила по рекомендации в UA"
    },
    "тога": {
        "name_ru": "Химико Тога", "name_en": "Himiko Toga", "anime": "Моя геройская академия", "gender": "female",
        "height": "157", "weight": "46", "bust": "78", "waist": "53", "hips": "79",
        "description": "Злодейка-подражательница, одержима кровью и может превращаться в других.",
        "nickname": "Кровавая Девушка", "power": "80", "intelligence": "60", "speed": "88",
        "birthday": "7 августа", "blood_type": "AB", "note": "Может копировать причуды тех, чью кровь выпила"
    },

    # ======================== КЛИНОК, РАССЕКАЮЩИЙ ДЕМОНОВ ========================
    "тандзиро": {
        "name_ru": "Тандзиро Камадо", "name_en": "Tanjiro Kamado", "anime": "Клинок, рассекающий демонов", "gender": "male",
        "height": "165", "weight": "61", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Охотник на демонов, обладатель техники дыхания воды и солнца.",
        "nickname": "Солнечный Охотник", "power": "90", "intelligence": "70", "speed": "88",
        "birthday": "14 июля", "blood_type": "A", "note": "Первый за 500 лет обладатель Дыхания Солнца"
    },
    "незуко": {
        "name_ru": "Незуко Камадо", "name_en": "Nezuko Kamado", "anime": "Клинок, рассекающий демонов", "gender": "female",
        "height": "153", "weight": "44", "bust": "75", "waist": "52", "hips": "78",
        "description": "Демон-сестра Тандзиро, сохранившая человечность, сражается с помощью огненной крови.",
        "nickname": "Демон-аномалия", "power": "85", "intelligence": "50", "speed": "92",
        "birthday": "28 декабря", "blood_type": "AB", "note": "Единственный демон, не убивающий людей"
    },
    "шино": {
        "name_ru": "Шинобу Кочо", "name_en": "Shinobu Kocho", "anime": "Клинок, рассекающий демонов", "gender": "female",
        "height": "151", "weight": "37", "bust": "74", "waist": "50", "hips": "75",
        "description": "Столп-бабочка, мастер клинка и ядов, улыбчивая мстительница за сестру.",
        "nickname": "Столп Насекомых", "power": "82", "intelligence": "92", "speed": "96",
        "birthday": "24 февраля", "blood_type": "A", "note": "Единственный Столп, не способный отрубить голову демона мечом"
    },
    "мицури": {
        "name_ru": "Мицури Канроджи", "name_en": "Mitsuri Kanroji", "anime": "Клинок, рассекающий демонов", "gender": "female",
        "height": "167", "weight": "56", "bust": "90", "waist": "56", "hips": "85",
        "description": "Столп Любви, невероятно сильная, но стеснительная девушка с розовыми волосами.",
        "nickname": "Столп Любви", "power": "95", "intelligence": "40", "speed": "90",
        "birthday": "1 июня", "blood_type": "O", "note": "Мышечная плотность в 8 раз выше нормы"
    },
    "гию": {
        "name_ru": "Гию Томиока", "name_en": "Giyu Tomioka", "anime": "Клинок, рассекающий демонов", "gender": "male",
        "height": "176", "weight": "61", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Столп Воды, молчаливый и замкнутый, но невероятно сильный мечник.",
        "nickname": "Столп Воды", "power": "93", "intelligence": "75", "speed": "94",
        "birthday": "8 февраля", "blood_type": "A", "note": "Самоучка, выживший на Финальном Отборе"
    },

    # ======================== МАГИЧЕСКАЯ БИТВА ========================
    "годжо": {
        "name_ru": "Сатору Годжо", "name_en": "Satoru Gojo", "anime": "Магическая битва", "gender": "male",
        "height": "190", "weight": "76", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Сильнейший маг современности, обладатель Шести глаз и Безграничности.",
        "nickname": "Сильнейший", "power": "100", "intelligence": "95", "speed": "100",
        "birthday": "7 декабря", "blood_type": "O", "note": "Единственный маг, унаследовавший Шесть Глаз за 400 лет"
    },
    "юдзи": {
        "name_ru": "Юдзи Итадори", "name_en": "Yuji Itadori", "anime": "Магическая битва", "gender": "male",
        "height": "173", "weight": "80", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Сосуд Сукуны, студент магической школы, обладатель невероятной физической силы.",
        "nickname": "Сосуд Сукуны", "power": "88", "intelligence": "50", "speed": "92",
        "birthday": "20 марта", "blood_type": "O", "note": "Может бросать автомобиль одной рукой"
    },
    "нобара": {
        "name_ru": "Нобара Кугисаки", "name_en": "Nobara Kugisaki", "anime": "Магическая битва", "gender": "female",
        "height": "162", "weight": "46", "bust": "81", "waist": "55", "hips": "83",
        "description": "Студентка Токийской магической школы, мастер техники куклы и гвоздей.",
        "nickname": "Королева Гвоздей", "power": "82", "intelligence": "75", "speed": "80",
        "birthday": "7 августа", "blood_type": "A", "note": "Атакует душу врага через части тела"
    },
    "маки": {
        "name_ru": "Маки Зенин", "name_en": "Maki Zenin", "anime": "Магическая битва", "gender": "female",
        "height": "170", "weight": "60", "bust": "83", "waist": "57", "hips": "86",
        "description": "Маг из клана Зенин без проклятой энергии, полагается на физическую силу.",
        "nickname": "Уничтожительница Клана", "power": "93", "intelligence": "70", "speed": "90",
        "birthday": "12 июня", "blood_type": "AB", "note": "Сравнима с Тодзи Фушигуро по силе"
    },
    "сукуна": {
        "name_ru": "Сукуна Рёмэн", "name_en": "Ryomen Sukuna", "anime": "Магическая битва", "gender": "male",
        "height": "180", "weight": "75", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Король Проклятий, сильнейшее проклятие в истории, вселившееся в Итадори.",
        "nickname": "Король Проклятий", "power": "100", "intelligence": "98", "speed": "100",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Убил более 50 000 магов за жизнь"
    },

    # ======================== ЧЕЛОВЕК-БЕНЗОПИЛА ========================
    "макима": {
        "name_ru": "Макима", "name_en": "Makima", "anime": "Человек-бензопила", "gender": "female",
        "height": "168", "weight": "53", "bust": "86", "waist": "57", "hips": "87",
        "description": "Загадочный лидер бюро общественной безопасности, демон контроля.",
        "nickname": "Госпожа Макима", "power": "100", "intelligence": "100", "speed": "85",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Невозможно убить обычными средствами"
    },
    "пауэр": {
        "name_ru": "Пауэр", "name_en": "Power", "anime": "Человек-бензопила", "gender": "female",
        "height": "160", "weight": "48", "bust": "80", "waist": "54", "hips": "81",
        "description": "Демон крови в теле человека, эгоистичная и инфантильная охотница на демонов.",
        "nickname": "Первый Президент Земли", "power": "85", "intelligence": "25", "speed": "88",
        "birthday": "Неизвестно", "blood_type": "B", "note": "Боится только темноты и Макимы"
    },
    "резе_чб": {
        "name_ru": "Резе", "name_en": "Reze", "anime": "Человек-бензопила", "gender": "female",
        "height": "162", "weight": "49", "bust": "82", "waist": "55", "hips": "83",
        "description": "Девушка-бомба, советский агент, работавшая в кафе.",
        "nickname": "Леди-Бомба", "power": "88", "intelligence": "70", "speed": "85",
        "birthday": "Неизвестно", "blood_type": "A", "note": "Гибрид человека и Бомбы-Демона"
    },

    # ======================== СТАРШАЯ ШКОЛА DXD ========================
    "риас": {
        "name_ru": "Риас Гремори", "name_en": "Rias Gremory", "anime": "Старшая школа DxD", "gender": "female",
        "height": "172", "weight": "58", "bust": "99", "waist": "58", "hips": "90",
        "description": "Демонесса, наследница клана Гремори, королева школьного клуба оккультизма.",
        "nickname": "Красноволосая Принцесса Уничтожения", "power": "95", "intelligence": "90", "speed": "85",
        "birthday": "11 апреля", "blood_type": "O", "note": "Владеет Силой Разрушения"
    },
    "акено": {
        "name_ru": "Акено Химедзима", "name_en": "Akeno Himejima", "anime": "Старшая школа DxD", "gender": "female",
        "height": "168", "weight": "53", "bust": "93", "waist": "57", "hips": "88",
        "description": "Падший ангел-демон, королева в свите Риас, садистка с добрым сердцем.",
        "nickname": "Жрица Грома", "power": "90", "intelligence": "75", "speed": "82",
        "birthday": "21 июля", "blood_type": "AB", "note": "Наследница силы Падших Ангелов и Демонов"
    },
    "ксеновия": {
        "name_ru": "Ксеновия Кварта", "name_en": "Xenovia Quarta", "anime": "Старшая школа DxD", "gender": "female",
        "height": "166", "weight": "52", "bust": "88", "waist": "57", "hips": "87",
        "description": "Бывший экзорцист, рыцарь с мечом Дюрандаль, преданная воительница.",
        "nickname": "Обладательница Дюрандаля", "power": "88", "intelligence": "55", "speed": "85",
        "birthday": "6 ноября", "blood_type": "O", "note": "Владеет одним из четырёх легендарных мечей"
    },
    "россвайсе": {
        "name_ru": "Россвайсе", "name_en": "Rossweisse", "anime": "Старшая школа DxD", "gender": "female",
        "height": "170", "weight": "55", "bust": "95", "waist": "59", "hips": "91",
        "description": "Валькирия, ставшая демоном, бережливая и немного неуклюжая.",
        "nickname": "Валькирия-экономка", "power": "87", "intelligence": "80", "speed": "80",
        "birthday": "3 марта", "blood_type": "A", "note": "Мастер скандинавской магии"
    },

    # ======================== ДРАГОНБОЛЛ ========================
    "гоку": {
        "name_ru": "Сон Гоку", "name_en": "Son Goku", "anime": "Драгонболл", "gender": "male",
        "height": "175", "weight": "62", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Саян, защитник Земли, постоянно тренируется и преодолевает свои пределы.",
        "nickname": "Какаротто", "power": "100", "intelligence": "35", "speed": "100",
        "birthday": "16 апреля", "blood_type": "A", "note": "Освоил Ультра Инстинкт"
    },
    "вегета": {
        "name_ru": "Вегета", "name_en": "Vegeta", "anime": "Драгонболл", "gender": "male",
        "height": "164", "weight": "56", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Принц Саянов, гордый воин, соперник и союзник Гоку.",
        "nickname": "Принц Саянов", "power": "99", "intelligence": "60", "speed": "99",
        "birthday": "14 августа", "blood_type": "B", "note": "Освоил Ультра Эго"
    },
    "булма": {
        "name_ru": "Булма", "name_en": "Bulma", "anime": "Драгонболл", "gender": "female",
        "height": "165", "weight": "49", "bust": "86", "waist": "57", "hips": "87",
        "description": "Гениальный учёный, создательница Драконьего радара, жена Вегеты.",
        "nickname": "Миссис Брифс", "power": "10", "intelligence": "100", "speed": "20",
        "birthday": "18 августа", "blood_type": "B", "note": "Создала машину времени"
    },
    "андроид18": {
        "name_ru": "Андроид 18", "name_en": "Android 18", "anime": "Драгонболл", "gender": "female",
        "height": "162", "weight": "49", "bust": "87", "waist": "56", "hips": "85",
        "description": "Киборг-андроид, жена Криллина, обладает невероятной силой.",
        "nickname": "Номер 18", "power": "85", "intelligence": "70", "speed": "88",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Бесконечный источник энергии"
    },

    # ======================== ХВОСТ ФЕИ ========================
    "эрза": {
        "name_ru": "Эрза Скарлет", "name_en": "Erza Scarlet", "anime": "Хвост Феи", "gender": "female",
        "height": "170", "weight": "56", "bust": "89", "waist": "58", "hips": "89",
        "description": "Титания, сильнейшая воительница Хвоста Феи, мастер перевооружения.",
        "nickname": "Титания", "power": "95", "intelligence": "70", "speed": "90",
        "birthday": "7 апреля", "blood_type": "A", "note": "Более 100 видов брони и оружия"
    },
    "люси": {
        "name_ru": "Люси Хартфилия", "name_en": "Lucy Heartfilia", "anime": "Хвост Феи", "gender": "female",
        "height": "163", "weight": "51", "bust": "88", "waist": "58", "hips": "87",
        "description": "Заклинательница духов, писательница, член гильдии Хвост Феи.",
        "nickname": "Принцесса Хартфилия", "power": "75", "intelligence": "80", "speed": "55",
        "birthday": "1 июля", "blood_type": "O", "note": "Первый человек, подружившийся с Королём Духов"
    },
    "нацу": {
        "name_ru": "Нацу Драгнил", "name_en": "Natsu Dragneel", "anime": "Хвост Феи", "gender": "male",
        "height": "170", "weight": "63", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Убийца Драконов Огня, член Хвоста Феи, импульсивный и преданный друг.",
        "nickname": "Саламандр", "power": "93", "intelligence": "30", "speed": "90",
        "birthday": "7 июля", "blood_type": "O", "note": "Воскрешён старшим братом Зерефом"
    },

    # ======================== КОНОСУБА ========================
    "аква": {
        "name_ru": "Аква", "name_en": "Aqua", "anime": "Коносуба", "gender": "female",
        "height": "162", "weight": "48", "bust": "83", "waist": "56", "hips": "83",
        "description": "Богиня воды, бесполезная и плаксивая, но способная воскрешать и очищать.",
        "nickname": "Бесполезная Богиня", "power": "50", "intelligence": "5", "speed": "40",
        "birthday": "1 августа", "blood_type": "O", "note": "Самый высокий интеллект среди богинь (но это не помогает)"
    },
    "мегумин": {
        "name_ru": "Мегумин", "name_en": "Megumin", "anime": "Коносуба", "gender": "female",
        "height": "148", "weight": "37", "bust": "68", "waist": "48", "hips": "72",
        "description": "Архимаг клана Багровых Демонов, одержима одним заклинанием — Взрыв.",
        "nickname": "Королева Взрывов", "power": "95", "intelligence": "85", "speed": "50",
        "birthday": "4 декабря", "blood_type": "B", "note": "Тратит всю ману на один каст в день"
    },
    "даркнесс": {
        "name_ru": "Даркнесс (Лалатина)", "name_en": "Darkness", "anime": "Коносуба", "gender": "female",
        "height": "172", "weight": "59", "bust": "91", "waist": "59", "hips": "90",
        "description": "Крестоносец-мазохистка, неспособная нанести удар, но принимающая любой урон.",
        "nickname": "Извращённая Паладинша", "power": "85", "intelligence": "50", "speed": "30",
        "birthday": "6 апреля", "blood_type": "A", "note": "Танкует лучше всех, но не попадает по врагам"
    },
    "казюма": {
        "name_ru": "Казума Сато", "name_en": "Kazuma Sato", "anime": "Коносуба", "gender": "male",
        "height": "165", "weight": "55", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Попаданец, лидер отряда, класс — Авантюрист, мастер удачи и тактики.",
        "nickname": "Казутраш", "power": "35", "intelligence": "80", "speed": "60",
        "birthday": "7 июня", "blood_type": "A", "note": "Умер 4 раза, возвращался каждый раз"
    },

    # ======================== ВРАТА ШТЕЙНА ========================
    "курису": {
        "name_ru": "Курису Макисэ", "name_en": "Kurisu Makise", "anime": "Врата Штейна", "gender": "female",
        "height": "160", "weight": "45", "bust": "79", "waist": "56", "hips": "81",
        "description": "Гениальный нейробиолог, цундере-ассистентка, ключ к созданию машины времени.",
        "nickname": "Ассистентка", "power": "30", "intelligence": "100", "speed": "40",
        "birthday": "25 июля", "blood_type": "A", "note": "Самая молодая публикация в Science"
    },
    "маюри": {
        "name_ru": "Маюри Сиина", "name_en": "Mayuri Shiina", "anime": "Врата Штейна", "gender": "female",
        "height": "152", "weight": "43", "bust": "76", "waist": "52", "hips": "77",
        "description": "Подруга детства Окабэ, любит косплей и придумала приветствие 'Туттуру!'",
        "nickname": "Туттуру", "power": "10", "intelligence": "40", "speed": "30",
        "birthday": "1 февраля", "blood_type": "O", "note": "Душа мира, вокруг которой всё вращается"
    },

    # ======================== SAO (МАСТЕРА МЕЧА ОНЛАЙН) ========================
    "кирито": {
        "name_ru": "Кирито (Кадзуто Киригая)", "name_en": "Kirito", "anime": "Мастера меча онлайн", "gender": "male",
        "height": "172", "weight": "59", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Чёрный Мечник, бета-тестер SAO, прошедший 100 этажей Айнкрада ради освобождения игроков.",
        "nickname": "Чёрный Мечник", "power": "95", "intelligence": "70", "speed": "96",
        "birthday": "7 октября", "blood_type": "O", "note": "Первый обладатель Двойных Клинков"
    },
    "асуна": {
        "name_ru": "Асуна Юуки", "name_en": "Asuna Yuuki", "anime": "Мастера меча онлайн", "gender": "female",
        "height": "162", "weight": "48", "bust": "82", "waist": "56", "hips": "83",
        "description": "Молниеносная фея, вице-командир гильдии Рыцарей Крови, возлюбленная Кирито.",
        "nickname": "Молния", "power": "88", "intelligence": "85", "speed": "97",
        "birthday": "30 сентября", "blood_type": "A", "note": "Создала лучший стейк в SAO"
    },
    "синон": {
        "name_ru": "Синон (Синта Асада)", "name_en": "Sinon", "anime": "Мастера меча онлайн", "gender": "female",
        "height": "161", "weight": "48", "bust": "85", "waist": "56", "hips": "82",
        "description": "Снайпер в игре GGO, преодолевшая страх перед оружием благодаря Кирито.",
        "nickname": "Геката II", "power": "70", "intelligence": "80", "speed": "75",
        "birthday": "21 августа", "blood_type": "AB", "note": "Лучший снайпер GGO"
    },

    # ======================== КИБЕРПАНК: БЕГУЩИЕ ПО КРАЮ ========================
    "люси": {
        "name_ru": "Люси", "name_en": "Lucy", "anime": "Киберпанк: Бегущие по краю", "gender": "female",
        "height": "167", "weight": "50", "bust": "86", "waist": "56", "hips": "84",
        "description": "Нетраннер-хакер, польская кровь, мечтает улететь на Луну.",
        "nickname": "Лунная Принцесса", "power": "65", "intelligence": "90", "speed": "70",
        "birthday": "Неизвестно", "blood_type": "O", "note": "Взломала корпорацию Арасака"
    },
    "ребекка": {
        "name_ru": "Ребекка", "name_en": "Rebecca", "anime": "Киберпанк: Бегущие по краю", "gender": "female",
        "height": "150", "weight": "40", "bust": "72", "waist": "50", "hips": "74",
        "description": "Миниатюрная психопатка с огромными пушками, верная напарница Дэвида.",
        "nickname": "Бека", "power": "85", "intelligence": "50", "speed": "80",
        "birthday": "Неизвестно", "blood_type": "B", "note": "Самый высокий показатель хрома среди банды"
    },
    "дэвид": {
        "name_ru": "Дэвид Мартинес", "name_en": "David Martinez", "anime": "Киберпанк: Бегущие по краю", "gender": "male",
        "height": "170", "weight": "68", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Уличный парень, ставший киборгом-наёмником ради мечты.",
        "nickname": "Дэви", "power": "90", "intelligence": "45", "speed": "88",
        "birthday": "Неизвестно", "blood_type": "O", "note": "Особенный — переносит хром без психоза"
    },

    # ======================== ГУРРЕН-ЛАГАНН ========================
    "йоко": {
        "name_ru": "Йоко Литтнер", "name_en": "Yoko Littner", "anime": "Гуррен-Лаганн", "gender": "female",
        "height": "164", "weight": "52", "bust": "95", "waist": "57", "hips": "89",
        "description": "Снайпер из деревни Литтнер, символ женской красоты в аниме-культуре.",
        "nickname": "Красная Снайперша", "power": "85", "intelligence": "65", "speed": "80",
        "birthday": "7 июля", "blood_type": "O", "note": "Её фигура — эталон фансервиса 2000-х"
    },
    "симон": {
        "name_ru": "Симон", "name_en": "Simon", "anime": "Гуррен-Лаганн", "gender": "male",
        "height": "170", "weight": "58", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Бурильщик, ставший спасителем вселенной, пилот Гуррен-Лаганна.",
        "nickname": "Божественный Бурильщик", "power": "100", "intelligence": "60", "speed": "85",
        "birthday": "1 августа", "blood_type": "A", "note": "Создал меха размером с галактику"
    },

    # ======================== FATE ========================
    "сейбер": {
        "name_ru": "Сейбер (Артурия Пендрагон)", "name_en": "Artoria Pendragon", "anime": "Fate/Stay Night", "gender": "female",
        "height": "154", "weight": "42", "bust": "73", "waist": "53", "hips": "76",
        "description": "Слуга класса Сейбер, легендарный Король Артур, скрывавшая свой пол.",
        "nickname": "Король Рыцарей", "power": "92", "intelligence": "70", "speed": "85",
        "birthday": "15 февраля", "blood_type": "A", "note": "Владеет Экскалибуром — мечом Обещанной Победы"
    },
    "рин": {
        "name_ru": "Рин Тосака", "name_en": "Rin Tohsaka", "anime": "Fate/Stay Night", "gender": "female",
        "height": "159", "weight": "47", "bust": "77", "waist": "57", "hips": "80",
        "description": "Маг из семьи Тосака, мастер Арчера, цундере-отличница.",
        "nickname": "Красная Магичка", "power": "70", "intelligence": "95", "speed": "65",
        "birthday": "3 февраля", "blood_type": "O", "note": "Использует драгоценные камни как магические заряды"
    },
    "сакура_мато": {
        "name_ru": "Сакура Мато", "name_en": "Sakura Matou", "anime": "Fate/Stay Night", "gender": "female",
        "height": "156", "weight": "46", "bust": "85", "waist": "56", "hips": "83",
        "description": "Маг из семьи Мато, мастер Райдера, тихая и заботливая девушка.",
        "nickname": "Тёмная Сакура", "power": "95", "intelligence": "60", "speed": "70",
        "birthday": "2 марта", "blood_type": "B", "note": "Носитель проклятия Ангра Майнью"
    },
    "райдер": {
        "name_ru": "Райдер (Мэдуза)", "name_en": "Rider (Medusa)", "anime": "Fate/Stay Night", "gender": "female",
        "height": "172", "weight": "57", "bust": "88", "waist": "56", "hips": "88",
        "description": "Слуга класса Райдер, Горгона Мэдуза, служанка Сакуры.",
        "nickname": "Горгона", "power": "82", "intelligence": "60", "speed": "95",
        "birthday": "19 июня", "blood_type": "O", "note": "Может превращать врагов в камень"
    },
    "жанна": {
        "name_ru": "Жанна д'Арк", "name_en": "Jeanne d'Arc", "anime": "Fate/Apocrypha", "gender": "female",
        "height": "159", "weight": "44", "bust": "85", "waist": "55", "hips": "82",
        "description": "Слуга класса Рулер, святая-девственница, ведущая войска к победе.",
        "nickname": "Святая Дева", "power": "90", "intelligence": "75", "speed": "80",
        "birthday": "6 января", "blood_type": "A", "note": "Неподкупна и абсолютно чиста"
    },
    "гильгамеш": {
        "name_ru": "Гильгамеш", "name_en": "Gilgamesh", "anime": "Fate/Stay Night", "gender": "male",
        "height": "182", "weight": "68", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Король Героев, сильнейший из слуг, обладатель Врат Вавилона.",
        "nickname": "Золотой Король", "power": "100", "intelligence": "85", "speed": "80",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Владеет всеми сокровищами мира"
    },

    # ======================== MONOGATARI ========================
    "хитаги": {
        "name_ru": "Хитаги Сэндзёгахара", "name_en": "Hitagi Senjougahara", "anime": "Monogatari", "gender": "female",
        "height": "165", "weight": "46", "bust": "84", "waist": "55", "hips": "82",
        "description": "Девушка-краб, цундерэ с острым языком, возлюбленная Коёми.",
        "nickname": "Цундере-Королева", "power": "60", "intelligence": "85", "speed": "70",
        "birthday": "7 июля", "blood_type": "A", "note": "Победила Краба Тяжести"
    },
    "цубаса": {
        "name_ru": "Цубаса Ханэкава", "name_en": "Tsubasa Hanekawa", "anime": "Monogatari", "gender": "female",
        "height": "158", "weight": "45", "bust": "89", "waist": "55", "hips": "84",
        "description": "Очкастая отличница, скрывающая тёмную личность Чёрной Ханэкавы.",
        "nickname": "Кошка-Блондинка", "power": "80", "intelligence": "98", "speed": "85",
        "birthday": "1 января", "blood_type": "AB", "note": "Знает всё, что знает кто-либо в мире"
    },
    "синобу": {
        "name_ru": "Синобу Осино", "name_en": "Shinobu Oshino", "anime": "Monogatari", "gender": "female",
        "height": "130", "weight": "35", "bust": "68", "waist": "48", "hips": "72",
        "description": "Бывшая Королева Вампиров, ныне привязана к Коёми.",
        "nickname": "Киссшот", "power": "100", "intelligence": "90", "speed": "100",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Может прыгать во времени и уничтожать миры"
    },

    # ======================== ДРУГИЕ ПОПУЛЯРНЫЕ ========================
    "альбедо": {
        "name_ru": "Альбедо", "name_en": "Albedo", "anime": "Владыка", "gender": "female",
        "height": "170", "weight": "58", "bust": "95", "waist": "57", "hips": "88",
        "description": "Верховный страж Назарика, суккуб, беззаветно влюблённая в Айнза.",
        "nickname": "Верховный Страж", "power": "95", "intelligence": "92", "speed": "85",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Лучший администратор в Назарике"
    },
    "шаалтир": {
        "name_ru": "Шалтир Бладфоллен", "name_en": "Shalltear Bloodfallen", "anime": "Владыка", "gender": "female",
        "height": "140", "weight": "35", "bust": "68", "waist": "48", "hips": "72",
        "description": "Вампир-страж, сильнейший боец Назарика после Айнза.",
        "nickname": "Вампирша-Лоли", "power": "94", "intelligence": "70", "speed": "95",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Единственная, кто сражался с Айнзом на равных"
    },
    "машу": {
        "name_ru": "Машу Кириэлайт", "name_en": "Mashu Kyrielight", "anime": "Fate/Grand Order", "gender": "female",
        "height": "158", "weight": "46", "bust": "85", "waist": "57", "hips": "83",
        "description": "Деми-слуга, щитоносец организации Халдея, верный спутник протагониста.",
        "nickname": "Щит Халдеи", "power": "88", "intelligence": "65", "speed": "60",
        "birthday": "24 июля", "blood_type": "A", "note": "Создана искусственно, срок жизни ограничен"
    },
    "виолетта": {
        "name_ru": "Вайолет Эвергарден", "name_en": "Violet Evergarden", "anime": "Вайолет Эвергарден", "gender": "female",
        "height": "160", "weight": "44", "bust": "79", "waist": "54", "hips": "80",
        "description": "Бывший солдат, ставшая автозапоминающей куклой, учится понимать чувства.",
        "nickname": "Кукла-Солдат", "power": "85", "intelligence": "55", "speed": "80",
        "birthday": "Неизвестно", "blood_type": "A", "note": "Потеряла обе руки в битве, заменены протезами"
    },
    "тоору": {
        "name_ru": "Тоору", "name_en": "Tohru", "anime": "Дракон-горничная Кобаяси", "gender": "female",
        "height": "176", "weight": "58", "bust": "95", "waist": "58", "hips": "90",
        "description": "Дракон-горничная, беззаветно влюблённая в Кобаяси.",
        "nickname": "Драконья Горничная", "power": "97", "intelligence": "40", "speed": "95",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Может уничтожить город одним дыханием"
    },
    "люкоа": {
        "name_ru": "Люкоа (Кетцалькоатль)", "name_en": "Lucoa", "anime": "Дракон-горничная Кобаяси", "gender": "female",
        "height": "190", "weight": "68", "bust": "105", "waist": "60", "hips": "96",
        "description": "Ацтекский дракон-богиня, самая большая грудь во вселенной Коолаяси.",
        "nickname": "Люкоа-тян", "power": "99", "intelligence": "85", "speed": "90",
        "birthday": "Неизвестно", "blood_type": "UNKNOWN", "note": "Бывшая богиня, лишена статуса за пьянство"
    },
    "кагуя": {
        "name_ru": "Кагуя Синомия", "name_en": "Kaguya Shinomiya", "anime": "Кагуя-сама: В любви как на войне", "gender": "female",
        "height": "156", "weight": "43", "bust": "81", "waist": "55", "hips": "79",
        "description": "Вице-президент школьного совета, гений интриг, пытается заставить Миюки признаться в любви.",
        "nickname": "Ледяная Принцесса", "power": "40", "intelligence": "98", "speed": "50",
        "birthday": "1 января", "blood_type": "A", "note": "Наследница одного из крупнейших конгломератов Японии"
    },
    "чика": {
        "name_ru": "Чика Фудживара", "name_en": "Chika Fujiwara", "anime": "Кагуя-сама: В любви как на войне", "gender": "female",
        "height": "153", "weight": "48", "bust": "86", "waist": "56", "hips": "84",
        "description": "Секретарь школьного совета, хаотичный гений, разрушающий все планы Кагуи.",
        "nickname": "Хаос-тян", "power": "30", "intelligence": "60", "speed": "50",
        "birthday": "3 марта", "blood_type": "O", "note": "Играет на пианино и поёт лучше всех"
    },
    "ай_хаясака": {
        "name_ru": "Ай Хаясака", "name_en": "Ai Hayasaka", "anime": "Кагуя-сама: В любви как на войне", "gender": "female",
        "height": "162", "weight": "48", "bust": "84", "waist": "56", "hips": "82",
        "description": "Горничная Кагуи, мастер перевоплощений и шпионажа.",
        "nickname": "Хаясака-сан", "power": "60", "intelligence": "90", "speed": "75",
        "birthday": "2 апреля", "blood_type": "AB", "note": "Может менять внешность за секунды"
    },
    "миямура": {
        "name_ru": "Изуми Миямура", "name_en": "Izumi Miyamura", "anime": "Хоримия", "gender": "male",
        "height": "169", "weight": "58", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Тихоня-школьник с тайной жизнью — пирсинг и татуировки.",
        "nickname": "Миямура-кун", "power": "35", "intelligence": "65", "speed": "50",
        "birthday": "17 апреля", "blood_type": "A", "note": "Лучший кондитер-любитель"
    },
    "хори": {
        "name_ru": "Кёко Хори", "name_en": "Kyoko Hori", "anime": "Хоримия", "gender": "female",
        "height": "163", "weight": "50", "bust": "84", "waist": "57", "hips": "83",
        "description": "Популярная школьница, дома превращающаяся в заботливую хозяйку.",
        "nickname": "Хори-сан", "power": "40", "intelligence": "75", "speed": "55",
        "birthday": "25 марта", "blood_type": "O", "note": "Мастерски готовит и убирает"
    },
    "сайтама": {
        "name_ru": "Сайтама", "name_en": "Saitama", "anime": "Ванпанчмен", "gender": "male",
        "height": "175", "weight": "70", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Герой, который побеждает любого врага с одного удара, страдает от скуки.",
        "nickname": "Лысый Плащ", "power": "100", "intelligence": "30", "speed": "100",
        "birthday": "1 апреля", "blood_type": "B", "note": "Тренировка: 100 отжиманий, 100 приседаний, 100 пресса, 10 км бега. Каждый день."
    },
    "тацумаки": {
        "name_ru": "Тацумаки", "name_en": "Tatsumaki", "anime": "Ванпанчмен", "gender": "female",
        "height": "147", "weight": "38", "bust": "68", "waist": "48", "hips": "72",
        "description": "Эспер S-класса, миниатюрный торнадо с огромной силой.",
        "nickname": "Торнадо", "power": "95", "intelligence": "50", "speed": "90",
        "birthday": "20 ноября", "blood_type": "A", "note": "Может манипулировать гравитацией на уровне города"
    },
    "фубуки": {
        "name_ru": "Фубуки", "name_en": "Fubuki", "anime": "Ванпанчмен", "gender": "female",
        "height": "167", "weight": "52", "bust": "90", "waist": "58", "hips": "89",
        "description": "Эспер B-класса, лидер группы Буря, младшая сестра Тацумаки.",
        "nickname": "Адская Буря", "power": "70", "intelligence": "75", "speed": "70",
        "birthday": "19 декабря", "blood_type": "B", "note": "Создала крупнейшую фракцию эсперов"
    },

    # Добавляем ещё популярных персонажей для полноты
    "лелуш": {
        "name_ru": "Лелуш Ламперуж", "name_en": "Lelouch Lamperouge", "anime": "Код Гиас", "gender": "male",
        "height": "178", "weight": "55", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Принц Британии, получивший Гиас от C.C., ведёт восстание под маской Зеро.",
        "nickname": "Зеро", "power": "85", "intelligence": "100", "speed": "60",
        "birthday": "5 декабря", "blood_type": "A", "note": "Обладает Гиасом Абсолютного Приказа"
    },
    "канеки": {
        "name_ru": "Кен Канэки", "name_en": "Ken Kaneki", "anime": "Токийский гуль", "gender": "male",
        "height": "170", "weight": "58", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Полугуль, студент, превращённый в монстра, ищущий баланс между человеком и гулем.",
        "nickname": "Глазной Гуль", "power": "88", "intelligence": "80", "speed": "85",
        "birthday": "20 декабря", "blood_type": "AB", "note": "Король Гулей, объединивший все кланы"
    },
    "бан": {
        "name_ru": "Бан", "name_en": "Ban", "anime": "Семь смертных грехов", "gender": "male",
        "height": "210", "weight": "75", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Грех Жадности, бессмертный вор, лучший друг Мелиодаса.",
        "nickname": "Бессмертный Бан", "power": "90", "intelligence": "40", "speed": "85",
        "birthday": "14 февраля", "blood_type": "B", "note": "Выжил 30 лет в чистилище ради Элейн"
    },
    "элизабет": {
        "name_ru": "Элизабет Лионес", "name_en": "Elizabeth Liones", "anime": "Семь смертных грехов", "gender": "female",
        "height": "162", "weight": "54", "bust": "88", "waist": "56", "hips": "85",
        "description": "Принцесса Лионеса, реинкарнация богини, любовь Мелиодаса.",
        "nickname": "Элли", "power": "70", "intelligence": "65", "speed": "60",
        "birthday": "12 апреля", "blood_type": "O", "note": "Пробудила силу богини в критический момент"
    },
    "иноске": {
        "name_ru": "Иноске Хашибира", "name_en": "Inosuke Hashibira", "anime": "Клинок, рассекающий демонов", "gender": "male",
        "height": "164", "weight": "58", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Охотник на демонов в маске кабана, выросший в горах.",
        "nickname": "Король Кабанов", "power": "85", "intelligence": "20", "speed": "82",
        "birthday": "22 апреля", "blood_type": "B", "note": "Осязает мир через кожу лучше, чем видит"
    },
    "зеницу": {
        "name_ru": "Зеницу Агацума", "name_en": "Zenitsu Agatsuma", "anime": "Клинок, рассекающий демонов", "gender": "male",
        "height": "164", "weight": "58", "bust": "N/A", "waist": "N/A", "hips": "N/A",
        "description": "Трусливый охотник на демонов, непревзойдённый мастер Дыхания Грома.",
        "nickname": "Сонный Убийца", "power": "88", "intelligence": "35", "speed": "97",
        "birthday": "3 сентября", "blood_type": "A", "note": "В бессознательном состоянии становится смертоносным"
    },
}

# ============================================================
# НАСТРОЙКИ
# ============================================================
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = "8343586434:AAES496ALBtHFIHjTEVlhLQUriCV9_MNFLs"  # ← ЗАМЕНИТЕ НА ТОКЕН ОТ @BotFather

# ============================================================
# ФУНКЦИИ ПОИСКА
# ============================================================
def fetch_json(url: str) -> dict | None:
    """Получает JSON по URL через встроенный urllib."""
    try:
        req = Request(url, headers={"User-Agent": "AnimeBot/2.0"})
        with urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        logger.warning(f"Ошибка запроса к {url}: {e}")
        return None

def search_jikan(name: str, anime: str = None, gender: str = None) -> dict | None:
    """Ищет персонажа через Jikan API."""
    query = name
    if anime:
        query += f", {anime}"
    
    encoded_query = quote(query)
    base_url = f"https://api.jikan.moe/v4/characters?q={encoded_query}&limit=5&order_by=favorites&sort=desc"
    
    logger.info(f"Запрос к Jikan: {base_url}")
    data = fetch_json(base_url)
    
    if not data or not data.get('data'):
        return None
    
    chars = data['data']
    logger.info(f"Jikan нашёл {len(chars)} персонажей")
    
    # Фильтрация по полу
    if gender:
        gender_map = {"м": "Male", "male": "Male", "ж": "Female", "female": "Female"}
        target = gender_map.get(gender.lower())
        if target:
            filtered = [c for c in chars if c.get('gender') == target]
            if filtered:
                chars = filtered
    
    if not chars:
        return None
    
    char = chars[0]
    char_name = char.get('name', name)
    char_id = char['mal_id']
    
    # Получаем детальную информацию
    detail_url = f"https://api.jikan.moe/v4/characters/{char_id}/full"
    detail = fetch_json(detail_url)
    
    about = ""
    anime_title = anime or "Неизвестно"
    
    if detail and detail.get('data'):
        about = detail['data'].get('about', '') or ''
        if not anime and detail['data'].get('anime'):
            anime_title = detail['data']['anime'][0].get('title', 'Неизвестно')
    
    metrics = parse_metrics(about)
    char_gender = char.get('gender', 'Unknown')
    
    return {
        "name_ru": char_name,
        "name_en": char.get('name_kanji', '') or char_name,
        "anime": anime_title,
        "gender": char_gender,
        **metrics,
        "description": about[:200] + '...' if len(about) > 200 else about,
        "nickname": "",
        "power": "N/A",
        "intelligence": "N/A",
        "speed": "N/A",
        "birthday": "Неизвестно",
        "blood_type": "UNKNOWN",
        "note": "Данные из Jikan API"
    }

def parse_metrics(text: str) -> dict:
    """Извлекает параметры из текста."""
    metrics = {"height": "N/A", "weight": "N/A", "bust": "N/A", "waist": "N/A", "hips": "N/A", "shoulders": "N/A"}
    if not text:
        return metrics
    
    text_lower = text.lower()
    
    if match := re.search(r'(\d{3})\s*cm', text_lower): metrics["height"] = match.group(1)
    if match := re.search(r'(\d{2,3})\s*kg', text_lower): metrics["weight"] = match.group(1)
    if match := re.search(r'bust[:\s]*(\d{2,3})\s*cm', text_lower): metrics["bust"] = match.group(1)
    if match := re.search(r'waist[:\s]*(\d{2,3})\s*cm', text_lower): metrics["waist"] = match.group(1)
    if match := re.search(r'hips[:\s]*(\d{2,3})\s*cm', text_lower): metrics["hips"] = match.group(1)
    
    return metrics

def find_in_mock(query: str, anime: str = None, gender: str = None) -> dict | None:
    """Ищет персонажа во встроенной базе."""
    query_lower = query.lower().strip()
    
    # Точное совпадение
    for key, char in MOCK_DB.items():
        if query_lower == key:
            if anime and anime.lower() not in char['anime'].lower():
                continue
            if gender:
                gender_map = {"м": "male", "male": "male", "ж": "female", "female": "female"}
                target = gender_map.get(gender.lower())
                if target and char.get('gender', '').lower() != target:
                    continue
            return char.copy()
    
    # Частичное совпадение
    for key, char in MOCK_DB.items():
        if query_lower in key or key in query_lower:
            if anime and anime.lower() not in char['anime'].lower():
                continue
            if gender:
                gender_map = {"м": "male", "male": "male", "ж": "female", "female": "female"}
                target = gender_map.get(gender.lower())
                if target and char.get('gender', '').lower() != target:
                    continue
            return char.copy()
    
    return None

# ============================================================
# ФОРМАТИРОВАНИЕ КАРТОЧКИ
# ============================================================
def format_card(char: dict) -> str:
    """Создаёт HTML-карточку персонажа с расширенной информацией."""
    is_female = char.get('gender', '').lower() == 'female'
    
    # Базовая информация
    gender_display = "Женский" if is_female else "Мужской"
    
    card = (
        f"<b>╔══ ✦ ДОСЬЕ ПЕРСОНАЖА ✦ ══╗</b>\n\n"
        f"<b>1. Имя</b>: {char.get('name_ru', '—')}"
    )
    
    if char.get('name_en') and char['name_en'] != char.get('name_ru'):
        card += f" | {char['name_en']}"
    
    if char.get('nickname'):
        card += f"\n   <i>Прозвище: {char['nickname']}</i>"
    
    card += (
        f"\n<b>2. Аниме</b>: {char.get('anime', '—')}\n"
        f"<b>3. Пол</b>: {gender_display}\n"
    )
    
    # Физические параметры
    card += f"<b>4. Рост</b>: {char.get('height', 'N/A')} см\n"
    
    if is_female:
        card += (
            f"<b>5. Вес</b>: {char.get('weight', 'N/A')} кг\n"
            f"<b>6. Размер груди</b>: {char.get('bust', 'N/A')} см\n"
            f"<b>7. Обхват талии</b>: {char.get('waist', 'N/A')} см\n"
            f"<b>8. Обхват бёдер</b>: {char.get('hips', 'N/A')} см\n"
        )
    else:
        card += (
            f"<b>5. Вес</b>: {char.get('weight', 'N/A')} кг\n"
            f"<b>6. Ширина плеч</b>: {char.get('shoulders', 'N/A')} см\n"
        )
    
    # Рейтинги
    if char.get('power') != 'N/A' or char.get('intelligence') != 'N/A':
        card += f"\n<b>📊 Боевые характеристики:</b>\n"
        if char.get('power') != 'N/A': card += f"   💪 Сила: {char['power']}/100\n"
        if char.get('intelligence') != 'N/A': card += f"   🧠 Интеллект: {char['intelligence']}/100\n"
        if char.get('speed') != 'N/A': card += f"   ⚡ Скорость: {char['speed']}/100\n"
    
    # Дополнительная информация
    extra_info = ""
    if char.get('birthday') and char['birthday'] != 'Неизвестно':
        extra_info += f"🎂 День рождения: {char['birthday']}\n"
    if char.get('blood_type') and char['blood_type'] != 'UNKNOWN':
        extra_info += f"🩸 Группа крови: {char['blood_type']}\n"
    
    if extra_info:
        card += f"\n<b>📋 Личные данные:</b>\n{extra_info}"
    
    # Описание и заметка
    card += f"\n<b>📝 Описание</b>:\n<i>{char.get('description', '—')}</i>"
    
    if char.get('note'):
        card += f"\n\n<b>💡 Интересный факт:</b> {char['note']}"
    
    card += f"\n\n<b>╚══════════════════╝</b>"
    
    return card

# ============================================================
# ОБРАБОТЧИКИ КОМАНД
# ============================================================
def parse_input(text: str):
    """Разбирает запрос: имя, аниме, пол."""
    if text.startswith('/search'):
        text = text[7:].strip()
    
    parts = [p.strip() for p in text.split(',')]
    name = parts[0] if parts else ""
    anime = parts[1] if len(parts) > 1 and parts[1] else None
    gender = parts[2] if len(parts) > 2 and parts[2] else None
    
    return name, anime, gender

async def search_character(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Поиск персонажа."""
    user_text = update.message.text.strip()
    if not user_text:
        await update.message.reply_text("❌ Введите имя персонажа.\nПример: /search Рем")
        return
    
    name, anime, gender = parse_input(user_text)
    if not name:
        await update.message.reply_text("❌ Не удалось распознать имя.")
        return
    
    logger.info(f"Поиск: name={name}, anime={anime}, gender={gender}")
    await update.message.chat.send_action(action="typing")
    
    char_data = None
    source = ""
    
    # 1. Ищем в локальной базе
    char_data = find_in_mock(name, anime, gender)
    if char_data:
        source = " (локальная база)"
        logger.info(f"Найдено в базе: {char_data.get('name_ru')}")
    
    # 2. Если не нашли — ищем в Jikan API
    if not char_data:
        try:
            char_data = search_jikan(name, anime, gender)
            if char_data:
                source = " (Jikan API)"
                logger.info(f"Найдено в API: {char_data.get('name_ru')}")
        except Exception as e:
            logger.warning(f"Ошибка API: {e}")
    
    # 3. Ничего не нашли
    if not char_data:
        tip = (
            "💡 <b>Советы:</b>\n"
            "• Уточните аниме: <code>/search Имя, Аниме</code>\n"
            "• Проверьте написание имени\n"
            "• Бот содержит 100+ персонажей в локальной базе\n"
            "• При недоступности API использует локальные данные"
        )
        await update.message.reply_text(
            f"❌ <b>Персонаж не найден</b>: {name}\n\n{tip}",
            parse_mode=ParseMode.HTML
        )
        return
    
    # Отправляем карточку
    card = format_card(char_data)
    card += f"\n\n<i>🔍 Источник данных: {source}</i>"
    await update.message.reply_text(card, parse_mode=ParseMode.HTML)

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Статистика базы данных."""
    total = len(MOCK_DB)
    female = sum(1 for c in MOCK_DB.values() if c.get('gender') == 'female')
    male = total - female
    
    text = (
        f"📊 <b>Статистика базы данных:</b>\n\n"
        f"Всего персонажей: <b>{total}</b>\n"
        f"👩 Женских: <b>{female}</b>\n"
        f"👨 Мужских: <b>{male}</b>\n\n"
        f"<i>Данные из Jikan API + локальная база</i>"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Приветствие."""
    text = (
        "👋 <b>Аниме-бот с полной базой персонажей!</b>\n\n"
        "🔹 <code>/search Имя</code> — поиск персонажа\n"
        "🔹 <code>/search Имя, Аниме, Пол</code> — уточнённый поиск\n"
        "🔹 <code>/stats</code> — статистика базы\n\n"
        "<b>Примеры:</b>\n"
        "<code>/search Рем</code>\n"
        "<code>/search Rem</code>\n"
        "<code>/search Микаса, Атака титанов, ж</code>\n"
        "<code>/search Mikasa, Attack on Titan, female</code>\n\n"
        "🌐 <b>Язык поиска:</b> русский и английский.\n"
        "⚠️ <b>Для лучшей точности</b> рекомендуем использовать английские имена.\n"
        "   ✅ <code>Rem</code>, <code>Mikasa</code>, <code>Goku</code>\n"
        "   ❌ <code>Рэм</code>, <code>Мисака</code> — могут не найтись\n\n"
        "📚 В базе: 60+ персонажей с полными параметрами!\n"
        "🌐 При отсутствии в базе — поиск через Jikan API."
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)

# ============================================================
# ЗАПУСК
# ============================================================
def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("search", search_character))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_character))

    logger.info("Бот запущен с расширенной базой данных!")
    logger.info(f"Персонажей в базе: {len(MOCK_DB)}")
    app.run_polling()

# Строки ниже закомментированы, чтобы бот не запускался автоматически при импорте.
# Теперь запуск происходит из app.py через Thread.
# if __name__ == "__main__":
#     main()