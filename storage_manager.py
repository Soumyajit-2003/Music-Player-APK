import json
from pathlib import Path


def load_json_file(file_path, default_value):
    try:
        file_path = Path(file_path)
        if file_path.is_file():
            with file_path.open("r", encoding="utf-8") as file:
                return json.load(file)
    except (OSError, json.JSONDecodeError):
        pass
    return default_value


def save_json_file(file_path, data, indent=None):
    try:
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open("w", encoding="utf-8") as file:
            if indent:
                json.dump(data, file, indent=indent)
            else:
                json.dump(data, file)
        return True
    except OSError:
        return False
