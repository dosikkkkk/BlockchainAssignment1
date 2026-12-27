"""Shared chain file, separate wallet file, and a lock for several clients."""
import json
import os
import time
from contextlib import contextmanager


def read(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


@contextmanager
def locked(path, timeout=10.0):
    """Only one client at a time may change the files."""
    lock = path + ".lock"
    start = time.time()
    while True:
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except (FileExistsError, PermissionError):
            if time.time() - start > timeout:
                raise RuntimeError("the file is locked; if no client is running, delete " + lock)
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(handle)
        os.remove(lock)
