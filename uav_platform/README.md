# UAV Mission Control

Учебное микросервисное приложение для практической работы по добавлению API Gateway.

## Компоненты и порты

| Компонент | Порт | Назначение |
|---|---:|---|
| Flight Logs Service | 5001 | Полётные логи |
| Missions Service | 5002 | Полётные задания |
| UAV Service | 5003 | Учёт беспилотных аппаратов |
| API Gateway | 8000 | Единая точка доступа |
| Web App | 5004 | Веб-интерфейс Flask |

## Установка

Откройте каталог `uav_platform` в PyCharm, создайте виртуальное окружение и выполните:

```bash
pip install -r requirements.txt
```

## Запуск

Запускайте каждый компонент в отдельном терминале из каталога `uav_platform`:

```bash
python flight_logs_service/app.py
python missions_service/app.py
python uav_service/app.py
uvicorn api_gateway.main:app --host 127.0.0.1 --port 8000
python web_app/app.py
```

Веб-интерфейс: http://127.0.0.1:5004  
Swagger UI: http://127.0.0.1:8000/docs  
Проверка состояния: http://127.0.0.1:8000/health

## Дополнительные задания

- Остановите Flight Logs Service и выполните GET /logs через Gateway: ожидаемый результат — HTTP 503, при этом другие сервисы продолжают работать.
- Для переноса Missions Service на порт 5012 в PowerShell выполните `$env:PORT="5012"`, затем `python missions_service/app.py`. В отдельном терминале перед запуском Gateway задайте `$env:MISSIONS_URL="http://127.0.0.1:5012"`.
- Для добавления четвёртого полётного лога отправьте POST /logs с полем `"id": 4`, затем проверьте GET /logs.
- Endpoint /health проверяет доступность всех трёх сервисов.
- API Gateway регистрирует HTTP-метод, путь, код ответа и длительность запроса через Python logging.

Данные хранятся в локальных JSON-файлах. Приложение является учебным прототипом: оно не подключается к автопилоту и не отправляет команды реальному БПЛА.
