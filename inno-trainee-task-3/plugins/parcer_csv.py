import pandas as pd

class ParcerCsv:
    """
    Class for parsing CSV files.
    """

    def __init__(self, filepath: str):
        """
        Initializes the ParcerCsv with the path to the CSV file.

        Args:
            filepath (str): Path to the CSV file.
        """
        self.filepath = filepath

    def read_csv(self) -> pd.DataFrame:
        """
        Reads the CSV file and returns a DataFrame.

        Returns:
            pd.DataFrame: DataFrame containing the CSV data.
        """
        df = pd.read_csv(self.filepath)

        records = df.to_dict(orient="records")

        if records:
            print(f"Successfully read {len(records)} records from {self.filepath}")
            return records
        else:
            print(f"Failed to read records from {self.filepath}")
            return []