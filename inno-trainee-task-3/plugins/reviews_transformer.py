import re
import pandas as pd

class ReviewsTransformer:
    """
    Class for transforming review data.
    """

    def __init__(self, filepath: str, null_replacement_value: str = "N/A", date_column: str = "at", content_column: str = "content"):
        """
        Initializes the ReviewsTransformer with the path to the CSV file.

        Args:
            filepath (str): Path to the CSV file containing review data.
            null_replacement_value (str): The value to replace nulls with. Default is "N/A".
            date_column (str): The name of the date column to sort by. Default is "review_date".
        """
        self.null_replacement_value = null_replacement_value
        self.filepath = filepath
        self.date_column = date_column  # Default date column name
        self.content_column = content_column  # Default content column name

    def replace_null_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Replaces null values in the CSV file with a specified value.

        Args:
            null_value (str): The value to replace nulls with. Default is "N/A".

        Returns:
            pd.DataFrame: A DataFrame with null values replaced.
        """
        str_cols = df.select_dtypes(include=["object", "string"]).columns
        for col in str_cols:
            df[col] = df[col].replace(r"^\s*(null|none|na|n/a)?\s*$", pd.NA, regex=True)
        return df.fillna(self.null_replacement_value)

    def sort_by_date(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Sorts the DataFrame by a specified date column.

        Args:
            data_column (str): The name of the date column to sort by. Default is "review_date".

        Returns:
            pd.DataFrame: A DataFrame sorted by the specified date column.
        """
        df = df.copy()
        df[self.date_column] = pd.to_datetime(df[self.date_column], errors='coerce')
        df.sort_values(by=self.date_column, inplace=True)
        return df

    def clean_content(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Cleans the content column by removing leading/trailing whitespace and replacing empty strings with a specified value.

        Args:
            content_column (str): The name of the content column to clean. Default is "content".

        Returns:
            pd.DataFrame: A DataFrame with cleaned content.
        """
        df = df.copy()
        if self.content_column not in df.columns:
            return df

        # Leave only letters, digits, punctuation, and whitespace in the content column
        pattern = re.compile(r"[^\w\s.,!?;:()\-—\"'«»]", flags=re.UNICODE)
        df[self.content_column] = (
            df[self.content_column]
            .astype("string")
            .str.replace(pattern, "", regex=True)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )
        return df