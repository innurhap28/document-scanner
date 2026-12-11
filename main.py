import argparse
from pathlib import Path

import cv2
import numpy as np

from scanner import scan


def read_image(path):
    data = np.fromfile(path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if image is None:
        raise ValueError(f"이미지를 읽을 수 없습니다: {path}")
    return image


def save_image(path, image):
    if image is None:
        raise ValueError("문서의 네 꼭짓점을 찾지 못했습니다.")
    if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("저장 형식은 JPG 또는 PNG를 사용하세요.")
    ok, encoded = cv2.imencode(path.suffix.lower(), image)
    if not ok:
        raise OSError(f"이미지 인코딩 실패: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded.tobytes())
    print(f"저장 완료: {path}")


def show(name, image):
    h, w = image.shape[:2]
    scale = min(1, 520 / w, 460 / h)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    cv2.imshow(name, cv2.resize(image, size, interpolation=cv2.INTER_AREA))


def preview(image, output, blur, low, high):
    panel = "Contours"
    cv2.namedWindow(panel)
    labels = ("Blur (2n+1)", "Canny low", "Canny high")
    try:
        for label, value, limit in zip(labels, (blur // 2, low, high), (15, 255, 255)):
            cv2.createTrackbar(label, panel, value, limit, lambda _: None)
        show("Original", image)
        previous = None
        while cv2.getWindowProperty(panel, cv2.WND_PROP_VISIBLE) >= 1:
            values = tuple(cv2.getTrackbarPos(label, panel) for label in labels)
            if values != previous:
                radius, low, high = values
                if low >= high:
                    low = min(low, 254)
                    high = low + 1
                    cv2.setTrackbarPos(labels[1], panel, low)
                    cv2.setTrackbarPos(labels[2], panel, high)
                stages = scan(image, 2 * radius + 1, low, high)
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
                    save_image(output, stages.result)
    finally:
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description="문서 사진을 정면 스캔본으로 보정합니다.")
    parser.add_argument("image", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--no-gui", action="store_true", help="창 없이 결과를 바로 저장")
    parser.add_argument("--blur", type=int, choices=range(1, 32, 2), default=5)
    parser.add_argument("--low", type=int, default=50)
    parser.add_argument("--high", type=int, default=150)
    args = parser.parse_args()
    output = args.output or Path("outputs/scans") / f"{args.image.stem}_scan.png"
    if output.resolve() == args.image.resolve():
        parser.error("출력 경로는 원본과 달라야 합니다.")
    if not 0 <= args.low < args.high <= 255:
        parser.error("임계값은 0 ≤ low < high ≤ 255로 지정하세요.")
    try:
        image = read_image(args.image)
        if args.no_gui:
            save_image(output, scan(image, args.blur, args.low, args.high).result)
        else:
            preview(image, output, args.blur, args.low, args.high)
    except (OSError, ValueError, cv2.error) as exc:
        parser.exit(1, f"스캔 실패: {exc}\n")


if __name__ == "__main__":
    main()
