import os

class Validator:
    @staticmethod
    def is_effectively_empty(filepath: str, skip_header: bool = False) -> bool:
        if os.path.getsize(filepath) == 0:
            return True

        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            if skip_header:
                next(f, None)  # Skip the header line of the CSV if needed

            for line in f:
                if line.strip():  # There is at least one character other than spaces, \r, and \n
                    return False

        return True

    @staticmethod
    def is_valid_csv(filepath: str, skip_header: bool = False) -> bool:
        if not os.path.exists(filepath):
            return False

        if os.path.getsize(filepath) == 0:
            return True

        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            if skip_header:
                next(f, None)  # Skip the header line of the CSV if needed

            for line in f:
                if line.strip():  # There is at least one character other than spaces, \r, and \n
                    return False

        return True

