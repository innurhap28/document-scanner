"""미리보기용 블러와 Canny 임계값 추천"""

import cv2
import numpy as np

from .scanner import DEFAULT_HIGH, DEFAULT_LOW, MAX_CANNY_THRESHOLD, Image, detection_image


def recommend(image: Image) -> tuple[int, int, int]:
    """검출 해상도의 노이즈와 그래디언트 분포로 추정한 커널 크기와 하한·상한"""
    gray = detection_image(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))

    # 국소 중앙값에서 벗어난 밝기 차이로 노이즈 수준을 근사한다.
    residual = cv2.absdiff(gray, cv2.medianBlur(gray, 3))
    noise = np.median(residual)
    blur = 3 if noise < 3 else 5 if noise < 8 else 7

    smooth = cv2.GaussianBlur(gray, (blur, blur), 0)
    dx = cv2.Sobel(smooth, cv2.CV_16S, 1, 0)
    dy = cv2.Sobel(smooth, cv2.CV_16S, 0, 1)
    magnitude = np.abs(dx) + np.abs(dy)  # 기본 Canny와 같은 L1 크기
    gradients = magnitude[magnitude > 0]
    if gradients.size == 0:
        return blur, DEFAULT_LOW, DEFAULT_HIGH
    high = int(np.clip(np.percentile(gradients, 90), 1, MAX_CANNY_THRESHOLD))
    return blur, high // 2, high
