"""One JSON file shared by all clients: {"blocks": [...], "pending": [...]}."""
import json
import os
from .block import make_genesis


def load(path):
    if not os.path.exists(path):
        data = {"blocks": [make_genesis()], "pending": []}   # new file -> genesis block
        save(path, data)
        return data
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
