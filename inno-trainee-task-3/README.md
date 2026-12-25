Для работы приложения требуется в папку `/test_data` внести файл `tiktok_google_play_reviews`

## Для запуска приложения выполните команды:

```bash
docker compose up airflow-init
docker compose up -d
```

Так как MongoDB запускался НЕ ЛОКАЛЬНО, надо настроить в Airflow подключение к Mongo, а именно:
1. 1 Connection с паролем и именем пользователя
2. 2 Переменные: mongo_db_name и mongo_collection_name (имя базы данных и имя коллекции соответственно)
