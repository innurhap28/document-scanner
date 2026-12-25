"""표준 ZIP의 밝기 분석 및 스캔 결과 비교"""
import argparse
import csv
from collections.abc import Iterator, Mapping, Sequence
from hashlib import sha256
from pathlib import Path
from typing import TypedDict
from zipfile import BadZipFile, ZipFile

import cv2
import matplotlib
import numpy as np
from numpy.typing import NDArray

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .output import RunDirectory
from .scanner import DEFAULT_BLUR, DEFAULT_HIGH, DEFAULT_LOW, Image, Scan, find_document, otsu_mask, scan


class BrightnessRow(TypedDict):
    """사진별 평균 밝기와 회색조 값 64 미만의 픽셀 비율"""

    number: int
    group: str
    mean_gray: float
    dark_fraction: float


class MeasurementRow(TypedDict):
    """사진과 설정별 스캔 결과 및 육안 판정"""

    number: int
    file: str
    group: str
    setting: str
    blur: int
    low: int
    high: int
    image_sha256: str
    result_signature: str
    candidate: int
    verdict: str


_SETTINGS = {
    "default": (DEFAULT_BLUR, DEFAULT_LOW, DEFAULT_HIGH),
    "weak": (3, 15, 60), "strong": (9, 80, 200),
    "blur_1": (1, DEFAULT_LOW, DEFAULT_HIGH), "blur_31": (31, DEFAULT_LOW, DEFAULT_HIGH),
    "canny_low": (DEFAULT_BLUR, 1, 10), "canny_high": (DEFAULT_BLUR, 200, 250),
}
_COMPARISON_PHOTOS = (9, 20)
_COMPARISON_SETTINGS = ("default", "canny_high")
_HISTOGRAM_BINS = 32
REVIEWS = Path(__file__).resolve().parents[1] / "reports" / "reviews.csv"


def evaluate(archive: Path, output: Path) -> None:
    """표준 사진 20장의 설정별 평가 및 결과 저장

    ZIP 수록 순서로 스캔하며, 기존 판정과 서명이 다른 문서 후보는 재검토로 기록한다.
    """
    with REVIEWS.open(encoding="utf-8", newline="") as stream:
        reviews = {(r["image_sha256"], r["setting"]): r for r in csv.DictReader(stream)}
    run = RunDirectory(output)
    measurements: list[MeasurementRow] = []
    brightness: list[BrightnessRow] = []
    diagnostics = []
    tiles: dict[str, list[Image]] = {name: [] for name in _SETTINGS}
    distributions = []
    with ZipFile(archive) as dataset:
        photos = [p for p in dataset.infolist() if Path(p.filename).suffix.lower() in {".png", ".jpg", ".jpeg"}]
        if len(photos) != 20:
            raise ValueError(f"표준 데이터 20장이 필요합니다. 입력 파일 수: {len(photos)}")
        for i, photo in enumerate(photos, 1):
            decoded = cv2.imdecode(np.frombuffer(dataset.read(photo), np.uint8), cv2.IMREAD_COLOR)
            if decoded is None:
                raise ValueError(f"{i:02}번 이미지 디코딩 실패")
            image = np.asarray(decoded, dtype=np.uint8)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            hist = cv2.calcHist([gray], [0], None, [_HISTOGRAM_BINS], [0, 256]).ravel()
            distributions.append(hist / gray.size)
            image_id = sha256(image.data).hexdigest()
            reference = reviews.get((image_id, "default"))
            if reference is None or int(reference["number"]) != i:
                raise ValueError(f"{i:02}번 이미지가 표준 데이터의 판정 기록과 다릅니다. ZIP 수록 순서를 확인하세요.")
            group = reference["group"]
            brightness.append(BrightnessRow(
                number=i, group=group, mean_gray=float(gray.mean()), dark_fraction=float(np.mean(gray < 64)),
            ))
            for name, params in _SETTINGS.items():
                stages = scan(image, *params)
                tiles[name].append(_review_tile(image, stages, i))
                review = reviews.get((image_id, name), {})
                signature = _result_signature(stages)
                verdict = "미검출" if stages.corners is None else "재검토"
                if signature == review.get("result_signature"):
                    verdict = review["verdict"]
                measurements.append(MeasurementRow(
                    number=i, file=photo.filename, group=group, setting=name,
                    blur=params[0], low=params[1], high=params[2], image_sha256=image_id,
                    result_signature=signature, candidate=int(stages.corners is not None), verdict=verdict,
                ))
                if i in _COMPARISON_PHOTOS and name in _COMPARISON_SETTINGS:
                    diagnostics.extend(_candidate_sources(i, name, stages))
    with run.for_write() as output:
        _save_comparisons(output, tiles)
    groups = [row["group"] for row in brightness]
    _histograms(distributions, groups, output)
    _write_csv(output / "results.csv", measurements)
    _write_csv(output / "brightness.csv", brightness)
    _write_csv(output / "candidate_sources.csv", diagnostics)
    _save_summaries(output, brightness, measurements)
    print(f"평가 결과 저장 완료: {output}")


def _write_csv(path: Path, rows: Sequence[Mapping[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _result_signature(stages: Scan) -> str:
    """꼭짓점과 보정본의 판정 대조용 해시

    미검출 시에는 문자열 "none"을 반환한다.
    """
    if stages.corners is None or stages.result is None:
        return "none"
    digest = sha256(stages.corners.tobytes())
    digest.update(stages.result.tobytes())
    return digest.hexdigest()


def _thumbnail(image: Image, width: int = 180, height: int = 180) -> Image:
    h, w = image.shape[:2]
    scale = min(width / w, height / h)
    small = cv2.resize(image, (max(1, round(w * scale)), max(1, round(h * scale))),
                       interpolation=cv2.INTER_AREA)
    canvas = np.full((height, width, 3), 235, np.uint8)
    if small.ndim == 2:
        small = cv2.cvtColor(small, cv2.COLOR_GRAY2BGR)
    canvas[:small.shape[0], :small.shape[1]] = small
    return canvas


def _review_tile(image: Image, stages: Scan, number: int) -> Image:
    marked = image.copy()
    if stages.corners is not None:
        cv2.polylines(marked, [stages.corners.astype(np.int32)], True, (0, 0, 255),
                      max(2, round(max(image.shape[:2]) / 200)))
    left = _thumbnail(marked)
    if stages.result is None:
        right = np.full_like(left, 235)
        cv2.putText(right, "No candidate", (12, right.shape[0] // 2), 0, 0.55, (60, 60, 60), 1)
    else:
        right = _thumbnail(stages.result)
    pair = cv2.hconcat([left, right])
    tile = cv2.copyMakeBorder(pair, 0, 24, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(tile, f"{number:02}", (5, pair.shape[0] + 18), 0, 0.55, (40, 40, 40), 1)
    return np.asarray(tile, dtype=np.uint8)


def _histograms(distributions: Sequence[NDArray[np.float32]], groups: Sequence[str], output: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    centers = (np.arange(_HISTOGRAM_BINS) + 0.5) * (256 / _HISTOGRAM_BINS)
    for ax, frontal, title in zip(axes, (True, False), ("Frontal / simple", "Difficult scenes")):
        group = [hist for label, hist in zip(groups, distributions) if (label == "정면") == frontal]
        ax.plot(centers, np.array(group).T, color="gray", alpha=0.35)
        ax.plot(centers, np.mean(group, axis=0), label="Group mean")
        ax.set(title=f"{title} (n={len(group)})", xlabel="Grayscale intensity", xlim=(0, 255))
        ax.legend()
    axes[0].set_ylabel("Fraction of pixels per bin")
    fig.tight_layout()
    fig.savefig(output / "brightness.png", dpi=130)
    plt.close(fig)


def _save_comparisons(output: Path, tiles: dict[str, list[Image]]) -> None:
    for name, group in tiles.items():
        rows = [cv2.hconcat(group[i:i + 4]) for i in range(0, len(group), 4)]
        if not cv2.imwrite(str(output / f"{name}.jpg"), cv2.vconcat(rows)):
            raise OSError(f"{name} 비교표 저장 실패")
    comparison = [cv2.hconcat([tiles[name][i - 1] for name in _COMPARISON_SETTINGS])
                  for i in _COMPARISON_PHOTOS]
    header = np.full((34, comparison[0].shape[1], 3), 255, np.uint8)
    for index, name in enumerate(_COMPARISON_SETTINGS):
        x = 10 + index * tiles[name][0].shape[1]
        blur, low, high = _SETTINGS[name]
        cv2.putText(header, f"Blur {blur} / Canny {low}, {high}", (x, 23),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (30, 30, 30), 1, cv2.LINE_AA)
    if not cv2.imwrite(str(output / "threshold_comparison.jpg"), cv2.vconcat([header] + comparison)):
        raise OSError("임계값 비교표 저장 실패")


def _save_summaries(output: Path, brightness: list[BrightnessRow], measurements: list[MeasurementRow]) -> None:
    """촬영 조건별 밝기와 설정별 판정 집계

    재검토가 남은 그룹은 성공률을 비워 둔다.
    """
    summary = []
    for frontal, label in ((True, "정면"), (False, "어려운 조건")):
        group_brightness = [row for row in brightness if (row["group"] == "정면") == frontal]
        summary.append({
            "group": label,
            "images": len(group_brightness),
            "mean_gray": np.mean([r["mean_gray"] for r in group_brightness]),
            "dark_percent": 100 * np.mean([r["dark_fraction"] for r in group_brightness]),
        })
    _write_csv(output / "brightness_summary.csv", summary)
    counts = []
    groups = ["전체"] + sorted({row["group"] for row in measurements})
    for name in _SETTINGS:
        for group in groups:
            rows = [r for r in measurements if r["setting"] == name
                    and (group == "전체" or r["group"] == group)]
            success = sum(r["verdict"] == "성공" for r in rows)
            pending = sum(r["verdict"] == "재검토" for r in rows)
            counts.append({
                "setting": name,
                "group": group,
                "images": len(rows),
                "candidates": sum(r["candidate"] for r in rows),
                "successes": success,
                "failures": len(rows) - success - pending,
                "pending": pending,
                "success_percent": 100 * success / len(rows) if rows and not pending else "",
            })
    _write_csv(output / "summary.csv", counts)


def _candidate_sources(number: int, setting: str, stages: Scan) -> Iterator[dict[str, object]]:
    """Canny와 Otsu를 따로 적용했을 때의 후보를 평가 CSV에 기록한다."""
    bright = otsu_mask(stages.blurred)
    empty = np.zeros_like(bright)
    for source, edges, mask in (("Canny", stages.edges, empty), ("Otsu", empty, bright)):
        corners = find_document(edges, mask)
        yield {
            "number": number,
            "setting": setting,
            "source": source,
            "preview_corners": corners.tolist() if corners is not None else "",
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path("outputs/analysis"))
    args = parser.parse_args()
    try:
        evaluate(args.archive, args.output)
    except (OSError, BadZipFile, ValueError, cv2.error) as error:
        parser.exit(1, f"평가 실패: {error}\n")
