"""문서 사진의 원근 보정 및 스캔

미리보기에서 s 키로 저장하고 q 또는 Esc 키로 종료합니다.
"""

import argparse
from pathlib import Path

import cv2

from document_scanner.image_io import read_image, save_image
from document_scanner.output import RunDirectory
from document_scanner.preview import preview
from document_scanner import scanner


def main() -> None:
    """스캔 옵션 확인 및 실행"""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("image", type=Path, metavar="IMAGE", help="원본 문서 사진 경로")
    parser.add_argument("-o", "--output", type=Path, metavar="FILE", help="저장할 JPG 또는 PNG 파일 경로")
    parser.add_argument("--no-gui", action="store_true", help="창 없이 결과를 바로 저장")

    settings = parser.add_argument_group("스캔 설정")
    settings.add_argument(
        "--blur", type=int, default=scanner.DEFAULT_BLUR, metavar="SIZE",
        help=f"블러 커널 크기 ({scanner.BLUR_SIZES[0]}~{scanner.BLUR_SIZES[-1]} 사이 홀수, 기본값 %(default)s)",
    )
    settings.add_argument("--low", type=int, default=scanner.DEFAULT_LOW, metavar="N", help="Canny 하한 임계값 (기본값 %(default)s)")
    settings.add_argument("--high", type=int, default=scanner.DEFAULT_HIGH, metavar="N", help="Canny 상한 임계값 (기본값 %(default)s)")
    args = parser.parse_args()
    output = args.output or Path("outputs/scans") / f"{args.image.stem}_scan.png"
    if output.resolve() == args.image.resolve():
        parser.error("출력 경로는 원본과 달라야 합니다.")
    try:
        scanner.validate_settings(args.blur, args.low, args.high)
    except ValueError as exc:
        parser.error(str(exc))
    try:
        image = read_image(args.image)
        if args.no_gui:
            result = scanner.scan(image, args.blur, args.low, args.high).result
            if result is None:
                raise scanner.DocumentNotFoundError()
            run = RunDirectory(output.parent) if args.output is None else None
            save_image(output, result, run=run)
        else:
            preview(image, output, args.blur, args.low, args.high)
    except (OSError, ValueError, cv2.error) as exc:
        parser.exit(1, f"스캔 실패 [{type(exc).__name__}]: {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "사용자에 의해 종료되었습니다.\n")


if __name__ == "__main__":
    main()
