"""표준 ZIP의 수록 순서로 밝기 분포와 육안 판정용 비교표를 만든다."""
import argparse
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .output import create_run_directory
from .scanner import scan


FRONTAL = {6, 12, 13, 18, 20}
SETTINGS = {"default": (5, 50, 150), "weak": (3, 15, 60), "strong": (9, 80, 200)}


def thumbnail(image, width=180, height=180):
    h, w = image.shape[:2]
    scale = min(width / w, height / h)
    small = cv2.resize(image, (max(1, round(w * scale)), max(1, round(h * scale))),
                       interpolation=cv2.INTER_AREA)
    canvas = np.full((height, width, 3), 235, np.uint8)
    if small.ndim == 2:
        small = cv2.cvtColor(small, cv2.COLOR_GRAY2BGR)
    canvas[:small.shape[0], :small.shape[1]] = small
    return canvas


def review_tile(image, stages, number):
    marked = image.copy()
    if stages.corners is not None:
        cv2.polylines(marked, [stages.corners.astype(np.int32)], True, (0, 0, 255),
                      max(2, round(max(image.shape[:2]) / 200)))
    right = np.full((180, 180, 3), 235, np.uint8)
    if stages.result is None:
        cv2.putText(right, "No candidate", (12, 90), 0, 0.55, (60, 60, 60), 1)
    else:
        right = thumbnail(stages.result)
    tile = cv2.vconcat([cv2.hconcat([thumbnail(marked), right]), np.full((24, 360, 3), 255, np.uint8)])
    cv2.putText(tile, f"{number:02}", (5, 198), 0, 0.55, (40, 40, 40), 1)
    return tile


def histograms(distributions, output):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, frontal, title in zip(axes, (True, False), ("Frontal / simple", "Difficult scenes")):
        group = [hist for i, hist in enumerate(distributions, 1) if (i in FRONTAL) == frontal]
        ax.plot(np.arange(32) * 8 + 4, np.array(group).T, color="gray", alpha=0.35)
        ax.plot(np.arange(32) * 8 + 4, np.mean(group, axis=0), label="Group mean")
        ax.set(title=f"{title} (n={len(group)})", xlabel="Grayscale intensity", xlim=(0, 255))
        ax.legend()
    axes[0].set_ylabel("Fraction of pixels per bin")
    fig.tight_layout()
    fig.savefig(output / "brightness.png", dpi=130)
    plt.close(fig)


def evaluate(archive, output):
    output = create_run_directory(output)
    tiles = {name: [] for name in SETTINGS}
    distributions = []
    with ZipFile(archive) as dataset:
        photos = [p for p in dataset.infolist() if Path(p.filename).suffix.lower() in {".png", ".jpg", ".jpeg"}]
        if len(photos) != 20:
            raise ValueError(f"표준 데이터 20장이 필요합니다. 입력 파일 수: {len(photos)}")
        for i, photo in enumerate(photos, 1):
            image = cv2.imdecode(np.frombuffer(dataset.read(photo), np.uint8), cv2.IMREAD_COLOR)
            if image is None:
                raise ValueError(f"{i:02}번 이미지 디코딩 실패")
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            hist = cv2.calcHist([gray], [0], None, [32], [0, 256]).ravel()
            distributions.append(hist / gray.size)
            for name, params in SETTINGS.items():
                tiles[name].append(review_tile(image, scan(image, *params), i))
    for name, group in tiles.items():
        rows = [cv2.hconcat(group[i:i + 4]) for i in range(0, len(group), 4)]
        if not cv2.imwrite(str(output / f"{name}.jpg"), cv2.vconcat(rows)):
            raise OSError(f"{name} 비교표 저장 실패")
    histograms(distributions, output)
    print(f"평가 결과 저장 완료: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path("outputs/analysis"))
    args = parser.parse_args()
    try:
        evaluate(args.archive, args.output)
    except (OSError, BadZipFile, ValueError, cv2.error) as error:
        parser.exit(1, f"평가 실패: {error}\n")
