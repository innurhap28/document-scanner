from collections.abc import Iterator
from contextlib import contextmanager, suppress
from datetime import datetime
from pathlib import Path


class RunDirectory:
    """첫 저장 시 생성해 실행 내내 사용하는 폴더"""

    def __init__(self, parent: Path) -> None:
        self.parent = parent
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.path: Path | None = None

    @contextmanager
    def for_write(self) -> Iterator[Path]:
        """쓰기용 폴더 경로 제공

        첫 쓰기에 실패하면 새로 만든 빈 폴더를 정리한다.
        """
        if self.path is not None:
            yield self.path
            return
        self.path = _create_run_directory(self.parent, self.timestamp)
        try:
            yield self.path
        except BaseException:
            # rmdir은 빈 폴더만 지우며, 정리 실패 시에도 원래 예외를 전달한다.
            with suppress(OSError):
                self.path.rmdir()
                self.path = None
            raise


def _create_run_directory(parent: Path, timestamp: str) -> Path:
    """실행 시각을 이름으로 쓰는 폴더 생성

    이름이 겹치면 _01부터 순번을 붙인다.
    """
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
