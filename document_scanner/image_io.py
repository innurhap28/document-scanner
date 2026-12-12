from contextlib import nullcontext
from io import BytesIO

import cv2
import numpy as np
from PIL import Image


def read_image(path):
    data = np.fromfile(path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if image is None:
        raise ValueError(f"이미지를 읽을 수 없습니다: {path}")
    return image


def save_image(path, image, *, run=None):
    if image is None:
        raise ValueError("문서의 네 꼭짓점을 찾지 못했습니다.")
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        buffer = BytesIO()
        Image.fromarray(image).save(buffer, format="PDF", resolution=300, quality=95)
        data = buffer.getvalue()
    elif suffix in {".jpg", ".jpeg", ".png"}:
        ok, encoded = cv2.imencode(suffix, image)
        if not ok:
            raise OSError(f"이미지 인코딩 실패: {path}")
        data = encoded.tobytes()
    else:
        raise ValueError("저장 형식은 JPG, PNG 또는 PDF를 사용하세요.")
    if run is None:
        path.parent.mkdir(parents=True, exist_ok=True)
        destination = nullcontext(path.parent)
    else:
        destination = run.for_write()
    with destination as directory:
        path = directory / path.name
        with path.open("xb") as stream:
            stream.write(data)
    print(f"저장 완료: {path}")
