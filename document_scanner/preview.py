from pathlib import Path

import cv2
import numpy as np

from .image_io import save_image
from .output import RunDirectory
from .scanner import BLUR_SIZES, MAX_CANNY_THRESHOLD, Image, scan


def show(name: str, image: Image) -> None:
    """가로세로 비율을 유지한 미리보기 표시"""
    h, w = image.shape[:2]
    scale = min(1, 520 / w, 460 / h)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    cv2.imshow(name, cv2.resize(image, size, interpolation=cv2.INTER_AREA))


def preview(image: Image, output: Path, blur: int, low: int, high: int) -> None:
    """트랙바로 조절하는 스캔 미리보기

    s 키로 저장하면 실행 폴더의 파일명에 순번과 현재 설정이 포함된다.
    """
    run = RunDirectory(output.parent)
    panel = "Contours"
    cv2.namedWindow(panel)
    labels = ("Blur (2n+1)", "Canny low", "Canny high")
    try:
        limits = (BLUR_SIZES[-1] // 2, MAX_CANNY_THRESHOLD, MAX_CANNY_THRESHOLD)
        for label, value, limit in zip(labels, (blur // 2, low, high), limits):
            cv2.createTrackbar(label, panel, value, limit, lambda _: None)
        show("Original", image)
        save_number = 1
        previous = None
        while cv2.getWindowProperty(panel, cv2.WND_PROP_VISIBLE) >= 1:
            values = tuple(cv2.getTrackbarPos(label, panel) for label in labels)
            if values != previous:
                radius, low, high = values
                if low >= high:
                    low = min(low, MAX_CANNY_THRESHOLD - 1)
                    high = low + 1
                    cv2.setTrackbarPos(labels[1], panel, low)
                    cv2.setTrackbarPos(labels[2], panel, high)
                blur = 2 * radius + 1
                stages = scan(image, blur, low, high)
                overlay = image.copy()
                if stages.corners is not None:
                    cv2.polylines(overlay, [stages.corners.astype(np.int32)], True, (0, 0, 255), 3)
                show("Preprocessed", stages.blurred)
                show("Edges", stages.edges)
                show(panel, overlay)
                if stages.result is None:
                    missing = np.zeros((100, 320), np.uint8)
                    cv2.putText(missing, "Document not found", (15, 55), 0, 0.9, 255, 2)
                    show("Result", missing)
                else:
                    show("Result", stages.result)
                previous = values
            key = cv2.waitKey(40) & 255
            if key in (27, ord("q")):
                break
            if key == ord("s"):
                if stages.result is None:
                    print("검출된 문서가 없습니다. 블러나 임계값을 조정하세요.")
                else:
                    name = f"{output.stem}_{save_number:03d}_blur{blur}_low{low}_high{high}{output.suffix}"
                    save_image(output.with_name(name), stages.result, run=run)
                    save_number += 1
    finally:
        cv2.destroyAllWindows()
