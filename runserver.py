
import os
from travel import app
from travel.database import run_sql_file

# print("Проверяем инициализацию БД...")
# try:
#     run_sql_file('db/base.sql')
#     run_sql_file('db/date.sql')
#     print("БД инициализирована")
# except Exception as e:
#     print(f"Ошибка инициализации БД: {e}")

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5555))
    app.run(host='0.0.0.0', port=port, debug=False) 