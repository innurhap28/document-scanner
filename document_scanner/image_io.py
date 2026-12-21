from contextlib import nullcontext, suppress
from pathlib import Path

import cv2
import numpy as np

from .output import RunDirectory
from .scanner import DocumentNotFoundError, Image


def read_image(path: str | Path) -> Image:
    """이미지 파일의 BGR 디코딩

    빈 파일이거나 디코딩할 수 없으면 ValueError가 발생한다.
    """
    data = np.fromfile(path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if image is None:
        raise ValueError(f"이미지를 읽을 수 없습니다: {path}")
    return image


def save_image(path: Path, image: Image | None, *, run: RunDirectory | None = None) -> None:
    """JPG 또는 PNG 파일 저장

    run을 지정하면 실행 폴더에 저장한다. 파일명이 겹치면 FileExistsError가 발생한다.
    """
    if image is None:
        raise DocumentNotFoundError()
    if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("저장 형식은 JPG 또는 PNG를 사용하세요.")
    ok, encoded = cv2.imencode(path.suffix.lower(), image)
    if not ok:
        raise OSError(f"이미지 인코딩 실패: {path}")
    if run is None:
        path.parent.mkdir(parents=True, exist_ok=True)
        destination = nullcontext(path.parent)
    else:
        destination = run.for_write()
    with destination as directory:
        path = directory / path.name
        new_file = path.open("xb")
        try:
            with new_file as stream:
                stream.write(encoded.tobytes())
        except BaseException:
            with suppress(OSError):
                path.unlink()
            raise
    print(f"저장 완료: {path}")
