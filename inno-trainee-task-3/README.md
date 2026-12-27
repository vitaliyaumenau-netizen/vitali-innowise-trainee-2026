# Обработка отзывов Google Play с Apache Airflow и MongoDB

Локальный учебный проект: Airflow ожидает CSV-файл с отзывами, проверяет его, преобразует данные и загружает результат в MongoDB.

## Состав проекта

- Apache Airflow 3.4.1, Python в официальном Docker-образе Airflow.
- Pandas — чтение и преобразование CSV.
- MongoDB — целевое хранилище. **Сервис MongoDB в текущем `docker-compose.yaml` не настроен**: MongoDB нужно запустить отдельно и сделать доступной контейнерам Airflow.
- PostgreSQL и Redis — инфраструктурные сервисы Airflow из Docker Compose.

`requirements.txt` содержит Python-зависимости DAG и плагинов, но не устанавливает Airflow: его версия задаётся образом `apache/airflow:3.4.1`.

## DAG-и

1. `decorator_file_sensor_example` запускается по расписанию `@daily`. Сенсор проверяет файл раз в 30 секунд, максимум два часа. Когда файл доступен и его время изменения новее начала интервала DAG, ветвление проверяет наличие строк данных, пропуская заголовок.
2. Для непустого файла задачи в `file_processing_group` заменяют строковые значения `null`/`none`/`na`/`n/a` и пустые строки на `-`, сортируют отзывы по колонке `at` и очищают `content`. Значения, которые Pandas уже прочитал как пропуски, заменяются на `N/A`. Итог записывается в `/opt/airflow/output/cleaned_data.csv`.
3. Успешная задача очистки публикует Asset `file:///opt/airflow/output/cleaned_data.csv`. `loader_file_sensor_dag` запускается по этому Asset и загружает CSV в MongoDB. Документы обновляются по уникальному `reviewId`, поэтому повторная загрузка не создаёт копии.

Если файл пустой или содержит только заголовок, DAG пишет сообщение через `empty_file.sh`, а задачу преобразования пропускает.

## Требования

- Docker Engine с Docker Compose v2.
- MongoDB, доступная из контейнеров Airflow.
- Достаточно ресурсов для запуска Airflow; Docker Compose рекомендует не менее 4 ГБ памяти и 2 CPU.

## Подготовка

Все команды ниже выполняются из каталога `inno-trainee-task-3`.

### 1. Настройте `.env`

Compose ожидает локальный файл `.env`; он не должен попадать в Git. Создайте его со своими значениями:

```dotenv
AIRFLOW_UID=50000
FERNET_KEY=<generate-a-fernet-key>
AIRFLOW__API_AUTH__JWT_SECRET=<generate-a-random-secret>
_AIRFLOW_WWW_USER_USERNAME=airflow
_AIRFLOW_WWW_USER_PASSWORD=<set-a-local-password>
_PIP_ADDITIONAL_REQUIREMENTS=pandas pymongo python-dotenv apache-airflow-providers-mongo
```

Airflow в Docker Compose устанавливает пакеты через `_PIP_ADDITIONAL_REQUIREMENTS` при старте контейнеров. Этот список соответствует зависимостям проекта и нужен, поскольку Compose не устанавливает пакеты непосредственно из `requirements.txt`. Такой способ подходит для локальной разработки; для постоянного окружения лучше собрать собственный образ Airflow с зависимостями.

Для генерации Fernet-ключа можно выполнить:

```bash
docker run --rm apache/airflow:3.4.1 python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Скопируйте полученное значение в `FERNET_KEY`. Задайте собственные значения для JWT-секрета и пароля Airflow; не добавляйте секреты в репозиторий.

### 2. Подготовьте CSV

Входной путь внутри контейнера:

```text
/opt/airflow/dags/test_data/tiktok_google_play_reviews.csv
```

Он соответствует файлу `dags/test_data/tiktok_google_play_reviews.csv` на хосте. В репозитории уже есть небольшой CSV для проверки; замените его или поместите туда файл с данными. CSV должен содержать заголовок и, как минимум, колонки `content`, `score`, `at`, `reviewId`.

### 3. Запустите Airflow

```bash
docker compose up airflow-init
docker compose up -d
```

Откройте <http://localhost:8080> и войдите с учётными данными из `.env`. Включите DAG `decorator_file_sensor_example`; после успешной обработки итогового файла Airflow должен запустить `loader_file_sensor_dag` по событию Asset.

Проверить состояние контейнеров и остановить их можно командами:

```bash
docker compose ps
docker compose down
```

`docker compose down` не удаляет volume PostgreSQL.

## MongoDB и настройки Airflow

Текущий Compose **не запускает MongoDB**. Запустите MongoDB отдельно, настройте учётную запись и убедитесь, что порт доступен контейнерам Airflow. В Docker Desktop для MongoDB на хосте обычно используют `host.docker.internal`, а не `localhost`: внутри контейнера `localhost` указывает на сам контейнер. В Linux может потребоваться отдельно настроить доступ контейнера к хосту. Если MongoDB находится в другом контейнере, подключите его к той же Docker-сети и используйте имя сервиса/контейнера.

В Airflow UI создайте Connection:

1. Откройте **Admin → Connections** и добавьте подключение с **Connection Id** `mongo`.
2. Выберите тип MongoDB, если он доступен. Укажите Host, Port (`27017`), Login и Password. Для локальной MongoDB без авторизации поля Login и Password оставьте пустыми.
3. Если требуется, укажите в Extra JSON, например:

   ```json
   {"authSource": "admin"}
   ```

   Либо задайте URI целиком в Extra:

   ```json
   {"uri": "mongodb://<user>:<password>@<host>:27017/?authSource=admin"}
   ```

   Подставьте собственные значения; символы в логине/пароле URI должны быть URL-кодированы.

Затем в **Admin → Variables** создайте:

| Key | Example value | Description |
| --- | --- | --- |
| `mongo_db_name` | `reviews_db` | Имя базы данных |
| `mongo_collection_name` | `reviews` | Имя коллекции |

## MongoDB Aggregations

Откройте целевую коллекцию в MongoDB Compass → **Aggregations** и выполните нужный pipeline. Поля и формат даты соответствуют текущему CSV и реализации в `mongo_re_1.py`, `mongo_re_2.py`, `mongo_re_3.py`.

### Топ-5 часто встречающихся комментариев

```json
[
  {"$match": {"content": {"$type": "string", "$ne": "-"}}},
  {"$group": {"_id": "$content", "count": {"$sum": 1}}},
  {"$sort": {"count": -1}},
  {"$limit": 5}
]
```

### Записи, где `content` короче 5 символов

```json
[
  {"$match": {"content": {"$type": "string"}}},
  {"$match": {"$expr": {"$lt": [{"$strLenCP": "$content"}, 5]}}}
]
```

### Средний рейтинг по дням

В исходном CSV `at` — строка вида `2022-04-05 23:18:30`. Pipeline преобразует её в дату, группирует по календарному дню UTC и возвращает дату дня как BSON Date в `_id`.

```json
[
  {
    "$set": {
      "atDate": {
        "$dateFromString": {
          "dateString": "$at",
          "format": "%Y-%m-%d %H:%M:%S",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {"$match": {"atDate": {"$ne": null}}},
  {
    "$group": {
      "_id": {
        "$dateTrunc": {
          "date": "$atDate",
          "unit": "day",
          "timezone": "UTC"
        }
      },
      "averageRating": {
        "$avg": {
          "$convert": {
            "input": "$score",
            "to": "double",
            "onError": null,
            "onNull": null
          }
        }
      }
    }
  },
  {"$sort": {"_id": 1}}
]
```

## Скриншот Airflow

Скриншот из запущенного Airflow в репозитории пока отсутствует. После запуска сохраните изображение DAG из Airflow UI, например в `docs/images/airflow-dags.png`, и добавьте его сюда:

```markdown
![Граф DAG в Airflow](docs/images/airflow-dags.png)
```
