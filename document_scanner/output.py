from collections.abc import Iterator
from contextlib import contextmanager, suppress
from datetime import datetime
from pathlib import Path


def create_run_directory(parent: Path, timestamp: str) -> Path:
    parent.mkdir(parents=True, exist_ok=True)
    index = 0
    while True:
        name = timestamp if index == 0 else f"{timestamp}_{index:02d}"
        directory = parent / name
        try:
            directory.mkdir()
        except FileExistsError:
            index += 1
        else:
            return directory


class RunDirectory:
    def __init__(self, parent: Path) -> None:
        self.parent = parent
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.path: Path | None = None

    @contextmanager
    def for_write(self) -> Iterator[Path]:
        if self.path is not None:
            yield self.path
            return
        self.path = create_run_directory(self.parent, self.timestamp)
        try:
            yield self.path
        except BaseException:
            # rmdir은 빈 폴더만 지우며, 정리 실패 시에도 원래 예외를 전달한다.
            with suppress(OSError):
                self.path.rmdir()
                self.path = None
            raise
