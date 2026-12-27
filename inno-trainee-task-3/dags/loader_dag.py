import datetime
import os
from dotenv import load_dotenv


from airflow.sdk import PokeReturnValue, dag, get_current_context, task, Asset
from plugins.file_loader_to_mongo import FileLoaderToMongo

PROCESSED_REVIEWS = Asset(
    "file:///opt/airflow/output/cleaned_data.csv"
)

@dag(
    dag_id="loader_file_sensor_dag",
    start_date=datetime.datetime(2025, 1, 1),
    schedule=PROCESSED_REVIEWS,
    catchup=False,
)
def loader_file_sensor_dag():

    @task()
    def process_file_loading(filepath: str):
        """
            Process the file loading

            Args:
                filepath: path to the file to process
        """
        load_dotenv()  # Load environment variables from .env file

        file_loader = FileLoaderToMongo.from_airflow(
            conn_id="mongo",
            db_var="mongo_db_name",
            collection_var="mongo_collection_name",
        )
        file_loader.load_file_to_mongo(filepath)

    process_file_loading("/opt/airflow/output/cleaned_data.csv")

loader_file_sensor_dag()