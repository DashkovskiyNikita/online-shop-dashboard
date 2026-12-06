Запуск
# 1. Перейти в backend
cd backend

# 2. Создать виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или: venv\Scripts\activate  # Windows

# 3. Установить зависимости
pip install -r requirements.txt

# 4. Настроить .env (указать свои данные PostgreSQL)
nano .env

# 5. Запустить FastAPI
python main.py
