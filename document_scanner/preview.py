from pathlib import Path

import cv2
import numpy as np

from .image_io import save_image
from .recommend import recommend
from .output import RunDirectory
from .scanner import BLUR_SIZES, MAX_CANNY_THRESHOLD, DocumentNotFoundError, Image, Scan, scan


_PANEL = "Contours"
# 영문 키와 한글 두벌식 입력(호환 자모 및 첫소리 자모)을 모두 허용한다.
_QUIT_KEYS = {27, *map(ord, "qQㅂㅃᄇᄈ")}
_RECOMMEND_KEYS = set(map(ord, "rRㄱㄲᄀᄁ"))
_SAVE_KEYS = set(map(ord, "sSㄴᄂ"))


def preview(image: Image, output: Path, blur: int, low: int, high: int) -> None:
    """트랙바로 조절하는 스캔 미리보기

    s 키로 저장하면 실행 폴더의 파일명에 순번과 현재 설정이 포함된다.
    """
    run = RunDirectory(output.parent)
    cv2.namedWindow(_PANEL)
    labels = ("Blur (2n+1)", "Canny low", "Canny high")
    try:
        suggested = recommend(image)
        limits = (BLUR_SIZES[-1] // 2, MAX_CANNY_THRESHOLD, MAX_CANNY_THRESHOLD)
        for label, value, limit in zip(labels, (blur // 2, low, high), limits):
            cv2.createTrackbar(label, _PANEL, value, limit, lambda _: None)
        _show("Original", image)
        save_number = 1
        previous = None
        document_ever_found: bool | None = None  # 첫 스캔 전
        while cv2.getWindowProperty(_PANEL, cv2.WND_PROP_VISIBLE) >= 1:
            values = tuple(cv2.getTrackbarPos(label, _PANEL) for label in labels)
            if values != previous:
                radius, low, high = values
                if low >= high:
                    low = min(low, MAX_CANNY_THRESHOLD - 1)
                    high = low + 1
                    cv2.setTrackbarPos(labels[1], _PANEL, low)
                    cv2.setTrackbarPos(labels[2], _PANEL, high)
                blur = 2 * radius + 1
                stages = scan(image, blur, low, high)
                document_ever_found = document_ever_found or stages.result is not None
                _show_stages(image, stages, suggested)
                previous = values
            # 한글 두벌식 자모까지 구분하도록 전체 키 코드를 읽는다.
            key = cv2.waitKeyEx(40)
            if key in _QUIT_KEYS:
                break
            if key in _RECOMMEND_KEYS:
                kernel, suggested_low, suggested_high = suggested
                for label, position in zip(labels, (kernel // 2, suggested_low, suggested_high)):
                    cv2.setTrackbarPos(label, _PANEL, position)
                previous = None
            if key in _SAVE_KEYS:
                if stages.result is None:
                    print("검출된 문서가 없습니다. 블러나 임계값을 조정하세요.")
                else:
                    name = f"{output.stem}_{save_number:03d}_blur{blur}_low{low}_high{high}{output.suffix}"
                    save_image(output.with_name(name), stages.result, run=run)
                    save_number += 1
        if document_ever_found is False:
            raise DocumentNotFoundError()
    finally:
        cv2.destroyAllWindows()


def _draw_hud(frame: Image, suggested: tuple[int, int, int]) -> Image:
    """Contours 표시 프레임의 추천 패널과 단축키 안내 바"""
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.45
    text_color = (225, 225, 225)
    shortcuts = "[R] Apply recommended [S] Save [Q] Quit"
    margin = 8
    bar_height = 26
    panel_height = 86
    text_width = cv2.getTextSize(shortcuts, font, scale, 1)[0][0]
    h, w = frame.shape[:2]
    # 좁거나 낮은 사진도 두 패널의 글자가 잘리거나 겹치지 않게 한다.
    canvas = np.zeros((max(h, panel_height + bar_height + 2 * margin),
                       max(w, text_width + 2 * margin), 3), np.uint8)
    canvas[:h, :w] = frame
    panel = canvas[margin:margin + panel_height, margin:margin + 181]
    bar = canvas[-bar_height:]
    for region in (panel, bar):
        cv2.convertScaleAbs(region, dst=region, alpha=0.35)

    def label(text, x, y, color=text_color):
        cv2.putText(canvas, text, (x, y), font, scale, color, 1, cv2.LINE_AA)

    label("RECOMMENDED", 2 * margin, margin + 17, (165, 235, 175))
    for row, (name, value) in enumerate(zip(("Blur kernel", "Canny low", "Canny high"), suggested)):
        y = margin + 37 + row * 19
        label(name, 2 * margin, y)
        label(str(value), margin + 126, y)
    label(shortcuts, margin, canvas.shape[0] - margin)
    return canvas


def _show(name: str, image: Image, suggested: tuple[int, int, int] | None = None) -> None:
    """가로세로 비율을 유지한 미리보기 표시"""
    h, w = image.shape[:2]
    scale = min(1, 520 / w, 460 / h)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    frame = cv2.resize(image, size, interpolation=cv2.INTER_AREA)
    if suggested is not None:
        frame = _draw_hud(frame, suggested)
    cv2.imshow(name, frame)


def _show_stages(image: Image, stages: Scan, suggested: tuple[int, int, int]) -> None:
    overlay = image.copy()
    if stages.corners is not None:
        cv2.polylines(overlay, [stages.corners.astype(np.int32)], True, (0, 0, 255), 3)
    _show("Preprocessed", stages.blurred)
    _show("Edges", stages.edges)
    _show(_PANEL, overlay, suggested)
    if stages.result is None:
        missing = np.zeros((100, 320), np.uint8)
        cv2.putText(missing, "Document not found", (15, 55), 0, 0.9, 255, 2)
        _show("Result", missing)
    else:
        _show("Result", stages.result)
