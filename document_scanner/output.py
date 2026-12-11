from datetime import datetime
from itertools import count


def create_run_directory(parent):
    parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    for index in count():
        name = timestamp if index == 0 else f"{timestamp}_{index:02d}"
        directory = parent / name
        try:
            directory.mkdir()
        except FileExistsError:
            continue
        return directory
