from dataclasses import dataclass

import cv2
import numpy as np
from numpy.typing import ArrayLike, NDArray


Image = NDArray[np.uint8]
Corners = NDArray[np.float32]

DEFAULT_BLUR = 5
DEFAULT_LOW = 50
DEFAULT_HIGH = 150
BLUR_SIZES = range(1, 32, 2)
MAX_CANNY_THRESHOLD = 255
_MAX_DETECTION_SIDE = 1200


class DocumentNotFoundError(ValueError):
    def __init__(self) -> None:
        super().__init__("입력 이미지에서 문서의 네 꼭짓점을 찾지 못했습니다.")


@dataclass
class Scan:
    """문서 검출 중간 이미지와 보정 결과

    blurred와 edges는 검출 해상도, corners는 원본 픽셀 좌표를 사용한다.
    미검출 시 corners와 result는 None이다.
    """

    blurred: Image
    edges: Image
    corners: Corners | None
    result: Image | None


def scan(image: Image, blur: int = DEFAULT_BLUR, low: int = DEFAULT_LOW, high: int = DEFAULT_HIGH) -> Scan:
    """BGR 사진의 문서 검출 및 스캔본 생성"""
    validate_settings(blur, low, high)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # 윤곽선 탐색 비용만 줄이고 최종 스캔은 원본 해상도로 만든다.
    h, w = gray.shape
    preview = detection_image(gray)
    blurred = cv2.GaussianBlur(preview, (blur, blur), 0)
    edges = cv2.Canny(blurred, low, high)
    corners = find_document(edges, otsu_mask(blurred))
    result = None
    if corners is not None:
        corners *= np.float32([w / edges.shape[1], h / edges.shape[0]])
        result = _rectify(gray, corners)
    return Scan(blurred, edges, corners, result)


def find_document(edges: Image, bright: Image) -> Corners | None:
    """Canny 에지와 Otsu 밝기 마스크를 이용한 문서 꼭짓점 검출

    조건에 맞는 볼록 사각형이 없으면 None을 반환한다.
    """
    outlines, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    regions, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h, w = edges.shape
    contours = list(outlines)
    for region in regions:
        x, y, rw, rh = cv2.boundingRect(region)
        if x > 0 and y > 0 and x + rw < w and y + rh < h:
            contours.append(region)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(contour) < edges.size * 0.05:
            break
        perimeter = cv2.arcLength(contour, True)
        polygon = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
        if len(polygon) == 4 and cv2.isContourConvex(polygon):
            return _order_corners(polygon)
    return None


def validate_settings(blur: int, low: int, high: int) -> None:
    """블러 크기와 Canny 임계값 검증

    허용 범위를 벗어나면 ValueError가 발생한다.
    """
    if blur not in BLUR_SIZES:
        raise ValueError(f"블러는 {BLUR_SIZES[0]}~{BLUR_SIZES[-1]} 사이 홀수로 지정하세요.")
    if not 0 <= low < high <= MAX_CANNY_THRESHOLD:
        raise ValueError(f"임계값은 0 ≤ low < high ≤ {MAX_CANNY_THRESHOLD}로 지정하세요.")


def detection_image(gray: Image) -> Image:
    """긴 변이 검출 해상도를 초과하면 비율을 유지해 축소한다."""
    height, width = gray.shape
    longest_side = max(height, width)
    if longest_side <= _MAX_DETECTION_SIDE:
        return gray
    scale = _MAX_DETECTION_SIDE / longest_side
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    return cv2.resize(gray, size, interpolation=cv2.INTER_AREA)


def otsu_mask(blurred: Image) -> Image:
    """블러 영상에서 밝은 영역의 윤곽을 찾기 위한 마스크를 만든다."""
    _, mask = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return mask


def _order_corners(points: ArrayLike) -> Corners:
    """좌상단부터 시계 방향으로 꼭짓점 정렬"""
    points = np.asarray(points, dtype=np.float32).reshape(4, 2)
    delta = points - points.mean(axis=0)
    ring = points[np.argsort(np.arctan2(delta[:, 1], delta[:, 0]))]
    start = min(range(4), key=lambda i: (ring[i].sum(), ring[i, 1]))
    return np.roll(ring, -start, axis=0)


def _rectify(gray: Image, corners: Corners) -> Image:
    """회색조 문서의 투시 보정 및 이진화

    꼭짓점은 좌상단부터 시계 방향으로 전달한다.
    """
    top_left, top_right, bottom_right, bottom_left = corners
    width = max(np.linalg.norm(top_right - top_left), np.linalg.norm(bottom_right - bottom_left))
    height = max(np.linalg.norm(bottom_left - top_left), np.linalg.norm(bottom_right - top_right))
    w, h = max(2, round(float(width)) + 1), max(2, round(float(height)) + 1)
    target = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    transform = cv2.getPerspectiveTransform(corners, target)
    flat = cv2.warpPerspective(gray, transform, (w, h))
    return cv2.adaptiveThreshold(flat, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, 31, 10)
