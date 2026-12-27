import datetime
import os
from pathlib import Path

import pandas as pd
from airflow.sdk import PokeReturnValue, dag, get_current_context, task, task_group, Asset
from plugins.reviews_csv_reader import ReviewsCsvReader
from plugins.reviews_transformer import ReviewsTransformer
from plugins.validator import Validator

PROCESSED_REVIEWS = Asset(
    "file:///opt/airflow/output/cleaned_data.csv"
)

@task_group(group_id="file_processing_group")
def file_processing_group(found_filepath: str):
    """
        Group of tasks for processing the file

        Args:
            found_filepath: path to the file to process
    """

    reader = ReviewsCsvReader()
    transformer = ReviewsTransformer(filepath=found_filepath)

    @task
    def replace_null_values(filepath: str) -> str:
        """
        
        Replaces null values in the CSV file with a specified value.
        
        Returns:
            str: path to the CSV file with null values replaced
        """

        OUTPUT_PATH = Path("/opt/airflow/tmp/replaced_null_values.csv")

        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        print(f"Replacing null values in file: {filepath}")
        df = reader.read(filepath)
        df = transformer.replace_null_values(df)
        df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")
        return str(OUTPUT_PATH)

    @task
    def sort_by_date(path: str) -> str:
        """
        Sorts the CSV file by a specified date column.
        
        Args:
            path (str): Path to the CSV file to sort.
            
        Returns:
            str: Path to the sorted CSV file.
            
        """

        OUTPUT_PATH: str = "/opt/airflow/tmp/sorted_data.csv"

        
        print(f"Sorting file by date: {path}")
        df = reader.read(path)
        df = transformer.sort_by_date(df)
        df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")
        return OUTPUT_PATH

    @task(outlets=[PROCESSED_REVIEWS])
    def clean_content(path: str) -> str:
        """
        
        Cleans the content column by removing leading/trailing whitespace and replacing empty strings with a specified value.

        Args:
            path (str): Path to the CSV file to clean.

        Returns:
            str: Path to the cleaned CSV file.

        """

        OUTPUT_PATH = Path("/opt/airflow/output/cleaned_data.csv")

        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        print(f"Cleaning content in file: {path}")
        df = reader.read(path)
        df = transformer.clean_content(df)
        df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")
        return str(OUTPUT_PATH)

    step1 = replace_null_values(found_filepath)
    step2 = sort_by_date(step1)
    return clean_content(step2)


@dag(
    dag_id="decorator_file_sensor_example",
    start_date=datetime.datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
)
def file_sensor_dag():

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

        file_mtime = os.path.getmtime(filepath)

        if file_mtime > context_time: 
            print("changes detected")
            return PokeReturnValue(is_done=True, xcom_value=filepath)
        
        # Not found changes, continue poking
        print("No changes detected, continue poking")
        return PokeReturnValue(is_done=False)

    @task.branch
    def process_file_size(found_filepath: str) -> str:
        """
            Checks if the file empty

            Args:
                found_filepath: path to the file to check

            Returns: 
                str: task_id of the next task to execute based on the file size
        """
        print(f"file size: {os.path.getsize(found_filepath)}")
        if Validator.is_effectively_empty(found_filepath, skip_header=True):
            print(f"File {found_filepath} is empty, skipping processing.")
            return "empty_file_processing"

        return "file_processing_group.replace_null_values"

    @task.bash
    def empty_file_processing(found_filepath: str):
        return f"/opt/airflow/scripts/empty_file.sh {found_filepath}"
    
    # @task
    # def process_file(found_filepath: str):
    #     print(f"File successfully found at path: {found_filepath}")
    #     # Logic for processing the file...

    # Linking tasks
    file_path = wait_for_file(
        "/opt/airflow/dags/test_data/tiktok_google_play_reviews.csv"
    )
    branch = process_file_size(file_path)
    empty_task = empty_file_processing(file_path)
    active_task = file_processing_group(file_path)

    branch >> [empty_task, active_task]

file_sensor_dag()