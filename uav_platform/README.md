# UAV Mission Control

Программный прототип для практической работы № 3-1 по добавлению API Gateway в микросервисное приложение.

## Компоненты

| Компонент | Порт | Назначение |
|---|---:|---|
| Flight Logs Service | 5001 | Полётные логи |
| Missions Service | 5002 | Полётные задания |
| UAV Service | 5003 | Учёт БПЛА |
| API Gateway | 8000 | Единая точка входа |
| Web App | 5004 | Интерфейс оператора |

## Установка

Откройте папку `uav_platform` в PyCharm. Создайте виртуальное окружение и установите зависимости:

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS/Linux:

```bash
source venv/bin/activate
pip install -r requirements.txt
```

## Запуск

Все команды выполняются из каталога `uav_platform`. Каждый компонент запускается в отдельном терминале PyCharm.

Терминал 1:

```bash
python flight_logs_service/app.py
```

Терминал 2:

```bash
python missions_service/app.py
```

Терминал 3:

```bash
python uav_service/app.py
```

Терминал 4:

```bash
uvicorn api_gateway.main:app --host 127.0.0.1 --port 8000 --reload
```

Терминал 5:

```bash
python web_app/app.py
```

## Адреса

- Веб-интерфейс: http://127.0.0.1:5004
- Swagger UI: http://127.0.0.1:8000/docs
- Состояние компонентов: http://127.0.0.1:8000/health
- Полётные логи: http://127.0.0.1:8000/logs
- Полётные задания: http://127.0.0.1:8000/missions
- Беспилотные аппараты: http://127.0.0.1:8000/uav

## Дополнительные задания

Отключение Flight Logs Service проверяет обработку HTTP 503. Перенос Missions Service на порт 5012 выполняется через переменные окружения. Добавление четвёртого полётного лога выполняется POST-запросом к /logs с ID 4. Endpoint /health агрегирует состояние трёх сервисов, а middleware API Gateway ведёт журнал запросов.

Перед изменением порта сначала остановите уже работающий Missions Service сочетанием Ctrl+C в его терминале.

Для проверки изменения порта в PowerShell:

```powershell
$env:PORT = "5012"
python missions_service/app.py
```

В терминале Gateway:

```powershell
$env:MISSIONS_URL = "http://127.0.0.1:5012"
uvicorn api_gateway.main:app --host 127.0.0.1 --port 8000 --reload
```

Приложение использует локальные JSON-файлы для демонстрационных данных. Оно не подключается к реальному автопилоту и не передаёт команды управления БПЛА.

## Основные маршруты Gateway

- `GET /logs`, `GET /logs/{log_id}`, `POST /logs`
- `GET /missions`, `GET /missions/{mission_id}`, `POST /missions`
- `GET /uav`, `GET /uav/{uav_id}`, `POST /uav`
- `GET /health`

Проверить описание контрактов можно в Swagger UI: http://127.0.0.1:8000/docs.

## Возможные проблемы

- **Address already in use.** Порт занят другим процессом. Остановите процесс или измените порт сервиса и соответствующий URL в переменных окружения Gateway.
- **ModuleNotFoundError.** Убедитесь, что виртуальное окружение активировано и зависимости установлены командой `pip install -r requirements.txt`.
- **503 Service Unavailable.** Проверьте, что все три микросервиса запущены на ожидаемых портах. Состояние каждого компонента можно проверить через `GET /health`.
- **Connection refused при обращении к Gateway.** Убедитесь, что API Gateway запущен на порту 8000.
- **Форма не сохраняет данные.** Проверьте обязательные поля формы, сообщения в интерфейсе и журналы терминалов соответствующих процессов.

## Остановка приложения

Перейдите в каждый из пяти терминалов и нажмите Ctrl+C: Flight Logs Service, Missions Service, UAV Service, API Gateway и Web App. После остановки процессов виртуальное окружение можно деактивировать командой:

```bash
deactivate
```
