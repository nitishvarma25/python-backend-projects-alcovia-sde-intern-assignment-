
import json
from pathlib import Path
from copy import deepcopy

# Project ke andar data folder ka path
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

# Original JSON files
FILE_NAMES = [
    "students",
    "parents",
    "coaches",
    "roadmaps",
    "sessions",
    "progress_logs",
    "faqs",
    "meta",
    "sample_calls"
]


def load_json(filename):
    """JSON file ko read karke Python data return karta hai."""

    file_path = DATA_DIR / f"{filename}.json"

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_all_data():
    """Saari JSON files ko load karta hai."""

    data = {}

    for filename in FILE_NAMES:
        data[filename] = load_json(filename)

    return data


# Original data ko ek baar load karna
ORIGINAL_DATA = load_all_data()

# Working copy: isi par hum future changes karenge
db = deepcopy(ORIGINAL_DATA)


def reset_data():
    db.clear()
    db.update(deepcopy(ORIGINAL_DATA))
    return db
