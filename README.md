# A 3-1. 휴대폰으로 찍은 종이를 똑바르게 펴서 스캔하게 만들기⁠⁠⁠⁠⁠⁠⁠

## 스캔 흐름

```mermaid
flowchart TD
    cli["main() · 인자 확인 및 이미지 읽기"] --> mode{"실행 모드"}
    mode -->|기본| gui["preview() · 트랙바 설정 읽기"]
    mode -->|--no-gui| scan["scan() · 회색조 변환 및 블러"]
    gui --> scan
    scan --> detect["Canny 엣지와 Otsu 밝기 마스크에서 사각형 찾기"]
    detect -->|검출| rectify["네 꼭짓점 정렬 → 투시 보정 → 적응형 이진화"]
    rectify -->|기본| view["단계별 미리보기"]
    detect -->|기본 모드에서 미검출| view
    view -->|트랙바 변경| gui
    view -->|검출 후 s 키| save["save_image() · JPG 또는 PNG 저장"]
    rectify -->|--no-gui| save
    detect -->|창 없이 실행 중 미검출| fail["오류 메시지 출력 후 종료"]
```

## 개발 환경 설정

Python 3.10 이상이 필요합니다. 프로젝트 루트에서 가상환경을 생성하고 활성화합니다.

```sh
python3.10 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell에서는 `py -3.10 -m venv .venv`로 생성하고 `.\.venv\Scripts\Activate.ps1`로 활성화합니다.

문서 처리용 OpenCV와 NumPy, 밝기 히스토그램 시각화용 Matplotlib를 설치하고 버전을 확인합니다.

```sh
python -m pip install -r requirements.txt
python -c "import cv2, numpy, matplotlib; print(cv2.__version__, numpy.__version__, matplotlib.__version__)"
```

## 스캔

```sh
python main.py "문서 사진.jpg"
```

원본, 전처리, 엣지, 윤곽, 결과 창이 열린다. Contours 창에서 블러와 Canny 임계값을 조절한다. 블러 슬라이더 값이 n이면 커널 크기는 2n+1이다. `s`로 현재 결과를 저장하고 `q` 또는 Esc로 종료한다.

Contours 창 좌측 상단의 `RECOMMENDED`에는 사진을 열 때 한 번 계산한 추천값이 표시된다. 블러 커널은 주변 픽셀의 중앙값과의 밝기 차이로, Canny 상한은 블러 적용 후 0보다 큰 그래디언트 크기의 90백분위수로 추정한다. 초기 트랙바는 실행 옵션을 따르며, `R` 키로 세 추천값을 한 번에 적용할 수 있다. 적용 후에도 각 트랙바를 개별 조절할 수 있다.

스캔 결과는 기본적으로 `outputs/scans/YYYY-MM-DD_HH-MM-SS/`에 저장한다. 폴더는 첫 저장 시 생성한다. 폴더명은 실행 시점의 로컬 시각이며, 같은 초의 폴더가 이미 있으면 이름 끝에 `_01`, `_02`가 차례로 붙는다.

미리보기에서 `s`를 누르면 같은 실행 폴더에 저장 순번, 적용된 블러 커널 크기, Canny 하한·상한을 담은 파일이 생긴다. 예를 들어 기본값으로 저장한 뒤 블러를 7로 바꿔 다시 저장하면 다음 두 파일이 생긴다.

```text
문서 사진_scan_001_blur5_low50_high150.png
문서 사진_scan_002_blur7_low50_high150.png
```

미리보기에서 `-o 경로/이름.jpg`를 주면 해당 경로 아래에 실행 폴더를 만들고 지정한 이름과 확장자를 사용한다.

창 없이 실행하면 실행 폴더에 `문서 사진_scan.png`를 저장한다. 이때 `-o`로 파일을 명시하면 지정한 위치에 바로 저장하며, 파일이 이미 있으면 오류로 종료한다.

```sh
python main.py "문서 사진.jpg" --no-gui --blur 5 --low 50 --high 150 -o outputs/scan.png
```

문서의 네 꼭짓점을 찾지 못하면 `--no-gui`는 `DocumentNotFoundError`를 표시하고 종료 코드 1을 반환한다. 미리보기에서는 설정을 조정해 다시 검출할 수 있으며, 한 번도 문서를 찾지 못한 채 종료하면 같은 오류를 표시한다.

## 평가 재현

[표준 데이터 ZIP](https://download.codyssey.kr/cv19_test_images.zip)을 받아 아래 명령을 실행한다. 압축을 풀 필요는 없다.

```sh
python -m document_scanner.evaluate cv19_test_images.zip
```

표준 이미지 20장에 기본·약한·강한 설정과 추가 네 설정을 적용한다. `outputs/analysis/YYYY-MM-DD_HH-MM-SS/`에 다음 파일이 생성된다. `--output`으로 상위 디렉터리를 지정할 수 있다.

| 결과 파일 | 확인할 내용 |
|---|---|
| `results.csv`, `summary.csv` | 사진·설정별 140건의 파라미터, 후보 유무와 판정, 설정·촬영 조건별 성공률 |
| `brightness.csv`, `brightness_summary.csv`, `brightness.png` | 사진별 평균 밝기와 밝기 64 미만 픽셀 비율, 정면 5장과 어려운 조건 15장의 평균 및 분포 |
| 설정별 JPG, `threshold_comparison.jpg` | 전체 사진의 검출 윤곽과 보정본, 09번·20번의 Canny 임계값 비교 |
| `candidate_sources.csv` | 09번·20번에서 Canny와 Otsu를 각각 적용해 얻은 후보 좌표 |

사진 번호는 표준 ZIP 수록 순서다. [판정 CSV](reports/reviews.csv)는 이미지별 촬영 그룹과 설정별 육안 판정을 보관한다. 실행 결과가 기존 판정과 달라진 후보는 `재검토`로 표시하고 해당 그룹의 성공률을 비워 둔다. 재검토할 때는 설정별 JPG에서 원본의 네 모서리와 보정본을 확인한 뒤, 판정 CSV의 해당 행에 새 `result_signature`와 판정을 기록하고 다시 실행한다. 성공 기준과 사례 해석은 [분석 보고서](reports/report.md)에 정리했다.

## 회귀 테스트

프로젝트 루트에서 다음 명령을 실행한다.

```sh
python -m unittest discover -s tests -v
```

스캔 테스트는 합성 이미지와 모의 키 입력으로 저장 동작을 확인한다. 표준 데이터 평가 테스트는 루트의 `cv19_test_images.zip`을 사용한다. ZIP이 다른 위치에 있으면 `SCANNER_TEST_ZIP` 환경 변수로 파일 경로를 지정한다. ZIP이 없으면 평가 테스트 한 개만 건너뛴다.

## 파일 구조

| Python 파일 | 역할과 주요 함수·클래스 |
|---|---|
| [main.py](main.py) | `main()`이 입력 경로와 옵션을 확인하고 미리보기 또는 창 없는 스캔을 실행한다. |
| [scanner.py](document_scanner/scanner.py) | `scan()`이 전체 처리를 맡는다. `find_document()`와 `order_corners()`가 문서의 네 꼭짓점을 찾고 정렬하며, `rectify()`가 투시 보정과 이진화를 수행한다. `Scan`은 단계별 이미지와 꼭짓점을 담는다. |
| [preview.py](document_scanner/preview.py) | `preview()`가 트랙바 변경 시 스캔을 다시 실행하고 저장·종료 키를 처리한다. `show()`는 창에 맞게 이미지를 축소해 표시한다. |
| [recommend.py](document_scanner/recommend.py) | `recommend()`가 미리보기에 표시할 블러 커널과 Canny 임계값을 계산한다. |
| [image_io.py](document_scanner/image_io.py) | `read_image()`가 파일을 컬러 이미지로 읽고, `save_image()`가 결과를 JPG 또는 PNG로 저장한다. |
| [output.py](document_scanner/output.py) | `RunDirectory.for_write()`가 첫 저장 시 실행 폴더를 만들고 이후 저장에서도 같은 폴더를 사용한다. |
| [evaluate.py](document_scanner/evaluate.py) | `evaluate()`가 표준 사진을 설정별로 스캔하고 비교 이미지와 CSV를 만든다. `BrightnessRow`는 사진별 밝기, `MeasurementRow`는 사진·설정별 평가 결과 한 행의 타입이다. |
| [`__init__.py`](document_scanner/__init__.py) | `document_scanner` 패키지의 초기화 파일이다. |
| [test_scanner.py](tests/test_scanner.py) | `ScannerRegressionTests`가 CLI와 미리보기의 저장 조건, 파일명, 기존 파일 보호를 검사한다. |
| [test_evaluation.py](tests/test_evaluation.py) | `EvaluationRegressionTests`가 표준 사진 20장의 평가 결과와 밝기 요약을 기존 기록과 대조한다. |

분석 보고서와 판정에 사용한 그림은 `reports/`에 있다. 실행 시 생성되는 스캔본과 평가 결과는 기본적으로 `outputs/`에 저장된다.
