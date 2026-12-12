from contextlib import contextmanager
from datetime import datetime
from itertools import count


def create_run_directory(parent, timestamp):
    parent.mkdir(parents=True, exist_ok=True)
    for index in count():
        name = timestamp if index == 0 else f"{timestamp}_{index:02d}"
        directory = parent / name
        try:
            directory.mkdir()
        except FileExistsError:
            continue
        return directory


class RunDirectory:
    def __init__(self, parent):
        self.parent = parent
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.path = None

    @contextmanager
    def for_write(self):
        if self.path is not None:
            yield self.path
            return
        self.path = create_run_directory(self.parent, self.timestamp)
        try:
            yield self.path
        except BaseException:
            # 첫 저장에 실패해도 이미 기록된 결과는 보존한다.
            if not any(self.path.iterdir()):
                self.path.rmdir()
                self.path = None
            raise
