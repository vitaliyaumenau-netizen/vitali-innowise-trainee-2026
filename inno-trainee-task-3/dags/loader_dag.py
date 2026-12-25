import datetime
import os
from dotenv import load_dotenv


from airflow.sdk import PokeReturnValue, dag, get_current_context, task
from plugins.file_loader_to_mongo import FileLoaderToMongo

@dag(
    dag_id="loader_file_sensor_dag",
    start_date=datetime.datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
)
def loader_file_sensor_dag():

    @task.sensor(
        poke_interval=30,       # Check every 30 seconds
        timeout=60 * 60 * 2,    # Timeout after 2 hours
        mode="reschedule",      # Free up worker slots while waiting
    )
    def wait_for_file(filepath: str):
        """
            Monitoring file for changes

            filepath: str - path to the file to monitor
        """
        if not os.path.exists(filepath):
            # Condition to check if the file has been modified since the last check
            print("File not found, continue poking")
            return PokeReturnValue(is_done=False)

        context = get_current_context()
        ref_date = context.get("data_interval_start") or context.get("logical_date") or context["dag_run"].start_date
        context_time = ref_date.timestamp()

        file_mtime = os.path.getatime(filepath)

        if file_mtime > context_time: 
            print("changes detected")
            return PokeReturnValue(is_done=True, xcom_value=filepath)
        
        # Not found changes, continue poking
        print("No changes detected, continue poking")
        return PokeReturnValue(is_done=False)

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

    file_path = wait_for_file(
        "/opt/airflow/output/cleaned_data.csv"
    )
    process_file_loading(file_path)

loader_file_sensor_dag()