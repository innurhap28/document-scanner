from dataclasses import dataclass

import cv2
import numpy as np
from numpy.typing import ArrayLike, NDArray


Image = NDArray[np.uint8]
Corners = NDArray[np.float32]


@dataclass
class Scan:
    blurred: Image
    edges: Image
    corners: Corners | None
    result: Image | None


def order_corners(points: ArrayLike) -> Corners:
    """중심을 기준으로 시계 방향으로 돌며 좌상단부터 배치한다."""
    points = np.asarray(points, dtype=np.float32).reshape(4, 2)
    delta = points - points.mean(axis=0)
    ring = points[np.argsort(np.arctan2(delta[:, 1], delta[:, 0]))]
    start = min(range(4), key=lambda i: (ring[i].sum(), ring[i, 1]))
    return np.roll(ring, -start, axis=0)


def find_document(edges: Image, bright: Image) -> Corners | None:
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
            return order_corners(polygon)
    return None


def rectify(gray: Image, corners: Corners) -> Image:
    top_left, top_right, bottom_right, bottom_left = corners
    width = max(np.linalg.norm(top_right - top_left), np.linalg.norm(bottom_right - bottom_left))
    height = max(np.linalg.norm(bottom_left - top_left), np.linalg.norm(bottom_right - top_right))
    w, h = max(2, round(float(width)) + 1), max(2, round(float(height)) + 1)
    target = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    transform = cv2.getPerspectiveTransform(corners, target)
    flat = cv2.warpPerspective(gray, transform, (w, h))
    return cv2.adaptiveThreshold(flat, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, 31, 10)


def scan(image: Image, blur: int = 5, low: int = 50, high: int = 150) -> Scan:
    if blur not in range(1, 32, 2) or not 0 <= low < high <= 255:
        raise ValueError("블러는 1~31 사이 홀수, 임계값은 0 ≤ low < high ≤ 255로 지정하세요.")
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # 윤곽선 탐색 비용만 줄이고 최종 스캔은 원본 해상도로 만든다.
    h, w = gray.shape
    scale = min(1, 1200 / max(h, w))
    preview = cv2.resize(gray, (max(1, round(w * scale)), max(1, round(h * scale))),
                         interpolation=cv2.INTER_AREA)
    blurred = cv2.GaussianBlur(preview, (blur, blur), 0)
    edges = cv2.Canny(blurred, low, high)
    _, bright = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    corners = find_document(edges, bright)
    result = None
    if corners is not None:
        corners *= np.float32([w / edges.shape[1], h / edges.shape[0]])
        result = rectify(gray, corners)
    return Scan(blurred, edges, corners, result)
