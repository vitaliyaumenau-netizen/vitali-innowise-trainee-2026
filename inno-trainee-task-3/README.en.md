# Google Play Reviews Processing with Apache Airflow and MongoDB

A local learning project: Airflow waits for a CSV file containing reviews, validates it, transforms the data, and loads the result into MongoDB.

## Project components

- Apache Airflow 3.4.1, with Python provided by the official Airflow Docker image.
- Pandas for reading and transforming CSV data.
- MongoDB as the destination database. **MongoDB is not configured as a service in the current `docker-compose.yaml`**; start it separately and make it reachable from the Airflow containers.
- PostgreSQL and Redis as Airflow infrastructure services from Docker Compose.

`requirements.txt` lists the Python dependencies used by the DAGs and plugins. It does not install Airflow; the Airflow version is supplied by the `apache/airflow:3.4.1` image.

## DAGs

1. `decorator_file_sensor_example` runs on the `@daily` schedule. Its sensor checks the file every 30 seconds for up to two hours. Once the file exists and its modification time is later than the DAG data interval start, branching checks whether the file has data rows after the header.
2. For a non-empty file, tasks in `file_processing_group` replace the string values `null`/`none`/`na`/`n/a` and empty strings with `-`, sort reviews by the `at` column, and clean the `content` column. Values that Pandas has already read as missing are replaced with `N/A`. The final CSV is written to `/opt/airflow/output/cleaned_data.csv`.
3. When the clean-up task succeeds, it publishes the `file:///opt/airflow/output/cleaned_data.csv` Asset. `loader_file_sensor_dag` is scheduled by that Asset and loads the CSV into MongoDB. Documents are replaced/upserted by unique `reviewId`, so reloading does not create duplicates.

For an empty file or a file containing only a header, the DAG logs a message through `empty_file.sh` and skips the transformation tasks.

## Requirements

- Docker Engine with Docker Compose v2.
- MongoDB reachable from the Airflow containers.
- Sufficient resources to run Airflow; the Compose configuration recommends at least 4 GB of memory and 2 CPUs.

## Setup

Run the following commands from the `inno-trainee-task-3` directory.

### 1. Configure `.env`

Compose expects a local `.env` file. Do not commit it to Git. Create it with your own values:

```dotenv
AIRFLOW_UID=50000
FERNET_KEY=<generate-a-fernet-key>
AIRFLOW__API_AUTH__JWT_SECRET=<generate-a-random-secret>
_AIRFLOW_WWW_USER_USERNAME=airflow
_AIRFLOW_WWW_USER_PASSWORD=<set-a-local-password>
_PIP_ADDITIONAL_REQUIREMENTS=pandas pymongo python-dotenv apache-airflow-providers-mongo
```

The Compose setup installs packages through `_PIP_ADDITIONAL_REQUIREMENTS` when containers start. This list corresponds to the project dependencies and is needed because Compose does not install packages directly from `requirements.txt`. This is suitable for local development; for a persistent environment, build a custom Airflow image with the dependencies installed.

To generate a Fernet key, run:

```bash
docker run --rm apache/airflow:3.4.1 python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the output to `FERNET_KEY`. Set your own JWT secret and Airflow password; do not commit secrets to the repository.

### 2. Prepare the CSV

The input path inside the container is:

```text
/opt/airflow/dags/test_data/tiktok_google_play_reviews.csv
```

It maps to `dags/test_data/tiktok_google_play_reviews.csv` on the host. A small sample CSV is already included in the repository; replace it or put your input file there. The CSV should have a header and include at least the `content`, `score`, `at`, and `reviewId` columns.

### 3. Start Airflow

```bash
docker compose up airflow-init
docker compose up -d
```

Open <http://localhost:8080> and sign in with the credentials from `.env`. Enable `decorator_file_sensor_example`. After the final file is processed, Airflow should start `loader_file_sensor_dag` from the Asset event.

Check container status or stop the stack with:

```bash
docker compose ps
docker compose down
```

`docker compose down` keeps the PostgreSQL volume.

## MongoDB and Airflow configuration

The current Compose file **does not start MongoDB**. Start MongoDB separately, configure a database user, and make sure its port is reachable from the Airflow containers. For MongoDB running on the host, Docker Desktop commonly uses `host.docker.internal`, not `localhost`: inside a container, `localhost` refers to that container. On Linux, you may need to configure host access separately. If MongoDB runs in another container, connect it to the same Docker network and use its service/container name.

In the Airflow UI, create a Connection:

1. Open **Admin → Connections** and add a connection with **Connection Id** `mongo`.
2. Select MongoDB as the connection type if available. Set Host, Port (`27017`), Login, and Password. For a local MongoDB instance without authentication, leave Login and Password empty.
3. If needed, set Extra JSON, for example:

   ```json
   {"authSource": "admin"}
   ```

   Alternatively, provide the full URI in Extra:

   ```json
   {"uri": "mongodb://<user>:<password>@<host>:27017/?authSource=admin"}
   ```

   Replace the placeholders with your values; URI credentials must be URL-encoded.

Then create these variables in **Admin → Variables**:

| Key | Example value | Description |
| --- | --- | --- |
| `mongo_db_name` | `reviews_db` | Database name |
| `mongo_collection_name` | `reviews` | Collection name |

## MongoDB aggregations

Open the target collection in MongoDB Compass → **Aggregations** and run the desired pipeline. The fields and date format match the current CSV and the implementations in `mongo_re_1.py`, `mongo_re_2.py`, and `mongo_re_3.py`.

### Top 5 most frequent comments

```json
[
  {"$match": {"content": {"$type": "string", "$ne": "-"}}},
  {"$group": {"_id": "$content", "count": {"$sum": 1}}},
  {"$sort": {"count": -1}},
  {"$limit": 5}
]
```

### Entries where `content` is shorter than 5 characters

```json
[
  {"$match": {"content": {"$type": "string"}}},
  {"$match": {"$expr": {"$lt": [{"$strLenCP": "$content"}, 5]}}}
]
```

### Average rating per day

In the source CSV, `at` is a string such as `2022-04-05 23:18:30`. This pipeline converts it to a date, groups by UTC calendar day, and returns the day as a BSON Date in `_id`.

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

## Airflow screenshot

An Airflow UI screenshot is not currently included in the repository. After starting Airflow, save a DAG screenshot, for example to `docs/images/airflow-dags.png`, and add it here:

```markdown
![Airflow DAG graph](docs/images/airflow-dags.png)
```
