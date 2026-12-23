# UAV Mission Control — REST-to-gRPC version

Учебное приложение для практической работы № 3-2. Внешний интерфейс Flask и API Gateway остаются REST/JSON; внутренние микросервисы работают по gRPC.

## Сервисы и порты

| Процесс | Порт | Протокол | Файл запуска |
|---|---:|---|---|
| Flight Logs Service | 5001 | gRPC | src_services/flight_logs_server.py |
| Missions Service | 5002 | gRPC | src_services/missions_server.py |
| UAV Service | 5003 | gRPC | src_services/uav_server.py |
| API Gateway | 8000 | REST наружу, gRPC внутрь | api_gateway/main.py |
| Web App | 5004 | REST/HTTP | web_app/app.py |

## Установка

Рекомендуется Python 3.10 или 3.11. Откройте каталог uav_platform в PyCharm и создайте виртуальное окружение:

~~~bash
python -m venv venv
~~~

Windows PowerShell:

~~~powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
~~~

macOS/Linux:

~~~bash
source venv/bin/activate
pip install -r requirements.txt
~~~

## Компиляция Protocol Buffers

Из корня uav_platform выполните команды:

~~~bash
python -m grpc_tools.protoc -I./protobufs --python_out=. --grpc_python_out=. ./protobufs/flight_logs.proto
python -m grpc_tools.protoc -I./protobufs --python_out=. --grpc_python_out=. ./protobufs/missions.proto
python -m grpc_tools.protoc -I./protobufs --python_out=. --grpc_python_out=. ./protobufs/uav.proto
~~~

Сгенерированные файлы размещаются в корне проекта. Они уже включены в репозиторий.

## Запуск пяти процессов

Все команды выполняются из корня uav_platform. Откройте пять терминалов PyCharm и оставьте процессы работающими.

Терминал 1:

~~~bash
python src_services/flight_logs_server.py
~~~

Терминал 2:

~~~bash
python src_services/missions_server.py
~~~

Терминал 3:

~~~bash
python src_services/uav_server.py
~~~

Терминал 4:

~~~bash
uvicorn api_gateway.main:app --host 0.0.0.0 --port 8000 --reload
~~~

Терминал 5:

~~~bash
python web_app/app.py
~~~

## Адреса проверки

- Web App: http://localhost:5004
- Swagger UI: http://localhost:8000/docs
- Проверка gRPC-сервисов через Gateway: http://localhost:8000/health
- Полётные логи: http://localhost:8000/logs
- Полётные задания: http://localhost:8000/missions
- Беспилотные аппараты: http://localhost:8000/uav

Открытие портов 5001–5003 в браузере не является тестом gRPC. Для проверки внутренних RPC используйте Gateway либо gRPC-клиент.

## Автоматический smoke test

Из каталога uav_platform выполните:

~~~bash
python smoke_test.py
~~~

Сценарий запускает три gRPC-сервера и Gateway, проверяет GET/POST маршруты, преобразование NOT_FOUND в HTTP 404, недоступность сервиса в HTTP 503 и страницы Flask Web App.

## Данные и ограничения

Демонстрационные данные хранятся в src_services/data. Прототип не подключается к автопилоту и не управляет реальным БПЛА. Он демонстрирует архитектуру обмена данными и трансформацию REST/JSON в gRPC/Protobuf.
