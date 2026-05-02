from flask import Flask
from threading import Thread
import bot  # Импортируем ваш основной файл с логикой

app = Flask(__name__)

@app.route('/health')
def health():
    return "OK", 200

if __name__ == '__main__':
    # Запускаем бота в отдельном потоке
    Thread(target=bot.main).start()
    # Запускаем Flask-сервер для проверок здоровья
    app.run(host='0.0.0.0', port=10000)