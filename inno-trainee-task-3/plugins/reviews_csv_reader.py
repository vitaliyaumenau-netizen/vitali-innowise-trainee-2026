import csv
import io
from typing import Callable, Iterable
import pandas as pd


LineRepairer = Callable[[Iterable[str]], str]


def repair_broken_reviews_lines(lines: Iterable[str]) -> str:
    cleaned_lines: list[str] = []
    iterator = iter(lines)

    header = next(iterator, None)
    if header is not None:
        cleaned_lines.append(header.rstrip("\r\n").rstrip(";"))

    for line in iterator:
        s = line.rstrip("\r\n").rstrip(";")
        if s.startswith('"') and s.endswith('"'):
            s = s[1:-1]
        s = s.replace('""', '"')
        cleaned_lines.append(s)

    return "\n".join(cleaned_lines)

def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    drop_cols = [c for c in df.columns if c.startswith("Unnamed:") or c == ""]
    return df.drop(columns=drop_cols, errors="ignore")


class ReviewsCsvReader:

    """ 
    
    A class to read CSV files containing review data. It handles potential issues with malformed CSV files by attempting to repair them.
    
    """

    def __init__(
        self,
        encoding: str = "utf-8",
        line_repairer: LineRepairer = repair_broken_reviews_lines,
        on_bad_lines: str = "warn",
    ) -> None:
        self.encoding = encoding
        self.line_repairer = line_repairer
        self.on_bad_lines = on_bad_lines

    def read(self, filepath: str) -> pd.DataFrame:
        """
        
        Reads a CSV file and returns a DataFrame. If the CSV is malformed, it attempts to repair it.

        Args:
            filepath (str): Path to the CSV file.

        Returns:
            pd.DataFrame: DataFrame containing the CSV data.

        """
        try:
            df = pd.read_csv(filepath, encoding=self.encoding)
            return _normalize_columns(df)
        except pd.errors.ParserError:
            with open(filepath, "r", encoding=self.encoding, errors="replace") as f:
                repaired_buffer = io.StringIO(self.line_repairer(f))

            return pd.read_csv(
                repaired_buffer,
                sep=",",
                engine="python",
                quoting=csv.QUOTE_MINIMAL,
                on_bad_lines=self.on_bad_lines,
            )