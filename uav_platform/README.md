# UAV Mission Control

Учебный программный прототип интеллектуальной системы работы с полётными логами, полётными заданиями и телеметрией БПЛА.

## Состав приложения

- Flight Logs Service — хранение и выдача полётных логов.
- Missions Service — создание и проверка полётных заданий.
- Telemetry Service — приём и выдача последней телеметрии.
- API Gateway — единая точка входа, маршрутизация запросов, обработка ошибок и агрегированная проверка доступности сервисов.
- Web App — браузерный интерфейс оператора.

Прототип работает с тестовыми данными и не подключается к реальному автопилоту. Он не отправляет команды управления БПЛА и не предназначен для выполнения реальных полётов.

## Запуск в PyCharm

1. Откройте папку uav_platform как проект.
2. Создайте виртуальное окружение Python.
3. В терминале установите зависимости:

    pip install -r requirements.txt

4. Запустите каждый компонент в отдельном терминале из корня uav_platform:

    python flight_logs_service/app.py
    python missions_service/app.py
    python telemetry_service/app.py
    uvicorn api_gateway.main:app --host 127.0.0.1 --port 8000 --reload
    python web_app/app.py

5. Откройте интерфейс: http://127.0.0.1:8080
6. Документация API Gateway: http://127.0.0.1:8000/docs
7. Состояние сервисов: http://127.0.0.1:8000/health

## Основные маршруты API

- GET и POST /logs
- GET /missions и POST /missions
- POST /missions/{mission_id}/validate
- GET /telemetry/latest и POST /telemetry
- GET /health — проверка всех внутренних сервисов.

Все запросы к внутренним сервисам выполняются через API Gateway. При недоступности внутреннего сервиса шлюз возвращает HTTP 503.
