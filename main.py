import argparse
from pathlib import Path

import cv2

from document_scanner.image_io import read_image, save_image
from document_scanner.output import create_run_directory
from document_scanner.preview import preview
from document_scanner.scanner import scan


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
        if args.output is None or not args.no_gui:
            output = create_run_directory(output.parent) / output.name
        if args.no_gui:
            save_image(output, scan(image, args.blur, args.low, args.high).result)
        else:
            preview(image, output, args.blur, args.low, args.high)
    except (OSError, ValueError, cv2.error) as exc:
        parser.exit(1, f"스캔 실패: {exc}\n")
    except KeyboardInterrupt:
        parser.exit(1, "사용자에 의해 종료되었습니다.\n")


if __name__ == "__main__":
    main()
