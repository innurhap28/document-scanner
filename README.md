# A 3-1. 휴대폰으로 찍은 종이를 똑바르게 펴서 스캔하게 만들기

휴대폰으로 비스듬히 찍은 영수증이나 서류 사진에서 종이의 네 모서리를 찾아, 정면에서 본 듯한 흑백 스캔본으로 저장하는 OpenCV 프로젝트.

## 설치

Python 3.10 이상이 필요합니다. 

**macOS · Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

가상환경을 활성화한 상태에서 필요한 패키지를 설치합니다.

```sh
python -m pip install -r requirements.txt
```

## 사용 방법

### 사진을 확인하고 저장하기

1. 문서 한 장의 네 모서리와 주변 바닥이 함께 보이는 사진을 준비하세요. 아래 명령에서 `영수증.jpg`를 내 사진의 경로로 바꿔 실행합니다.

   ```sh
   python main.py "영수증.jpg"
   ```

2. `Contours` 창에서 빨간 선이 종이의 네 변을 따라가는지, `Result` 창에서 글씨와 여백이 잘리지 않았는지 확인하세요. 표나 글자만 잡혔거나 `Document not found`가 보이면 `r`을 눌러 사진에 맞는 추천값을 적용해 보세요. 같은 창의 블러와 Canny 슬라이더를 움직이면 결과를 바로 비교할 수 있습니다.
3. 원하는 결과가 보이면 미리보기 창에서 `s`를 눌러 저장하고 `q` 또는 `Esc`로 닫으세요. 터미널의 `저장 완료` 메시지에 파일 경로가 표시됩니다.

첫 저장 때 `outputs/scans/` 아래에 실행 시각으로 이름을 붙인 폴더가 생깁니다. 예를 들어 기본 설정으로 저장한 첫 파일 이름은 `영수증_scan_001_blur5_low50_high150.png`입니다. 설정을 바꾸고 다시 `s`를 누르면 같은 폴더에 `002`번 파일이 생겨 두 결과를 비교할 수 있습니다.

### 창 없이 바로 저장하기

```sh
python main.py "영수증.jpg" --no-gui -o "outputs/영수증.png"
```

이 명령은 보정한 사진을 `outputs/영수증.png`에 바로 저장합니다. 같은 이름의 파일이 이미 있으면 다른 이름을 지정하세요. `-o`를 생략하면 기본 실행 폴더에 `영수증_scan.png`가 생깁니다. 문서를 찾지 못하면 `DocumentNotFoundError`와 종료 코드 1을 반환합니다. 이때는 같은 사진을 미리보기로 열어 윤곽을 확인하고 설정을 조절해 보세요.

### 실행 옵션

| 옵션 | 사용 방법 |
|---|---|
| `-o`, `--output` | JPG 또는 PNG 경로를 지정합니다. 미리보기에서 `-o outputs/영수증.jpg`를 주면 `outputs/` 아래 실행 폴더에 순번과 설정값이 붙은 JPG를 저장합니다. |
| `--blur` | 블러 커널 크기입니다. 1~31 사이 홀수를 쓰며 기본값은 5입니다. 미리보기 슬라이더의 값이 2이면 커널 크기는 5입니다(`2n+1`). |
| `--low`, `--high` | Canny 하한과 상한입니다. 기본값은 각각 50과 150이며, `0 ≤ low < high ≤ 255` 범위에서 지정합니다. |

## 코드 흐름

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
| [scanner.py](document_scanner/scanner.py) | `scan()`이 전체 처리를 맡는다. `find_document()`와 `_order_corners()`가 문서의 네 꼭짓점을 찾고 정렬하며, `_rectify()`가 투시 보정과 이진화를 수행한다. `Scan`은 단계별 이미지와 꼭짓점을 담는다. |
| [preview.py](document_scanner/preview.py) | `preview()`가 트랙바 변경 시 스캔을 다시 실행하고 저장·종료 키를 처리한다. `_show()`는 창에 맞게 이미지를 축소해 표시한다. |
| [recommend.py](document_scanner/recommend.py) | `recommend()`가 미리보기에 표시할 블러 커널과 Canny 임계값을 계산한다. |
| [image_io.py](document_scanner/image_io.py) | `read_image()`가 파일을 컬러 이미지로 읽고, `save_image()`가 결과를 JPG 또는 PNG로 저장한다. |
| [output.py](document_scanner/output.py) | `RunDirectory.for_write()`가 첫 저장 시 실행 폴더를 만들고 이후 저장에서도 같은 폴더를 사용한다. |
| [evaluate.py](document_scanner/evaluate.py) | `evaluate()`가 표준 사진을 설정별로 스캔하고 비교 이미지와 CSV를 만든다. `BrightnessRow`는 사진별 밝기, `MeasurementRow`는 사진·설정별 평가 결과 한 행의 타입이다. |
| [`__init__.py`](document_scanner/__init__.py) | `document_scanner` 패키지의 초기화 파일이다. |
| [test_scanner.py](tests/test_scanner.py) | `ScannerRegressionTests`가 CLI와 미리보기의 저장 조건, 파일명, 기존 파일 보호를 검사한다. |
| [test_evaluation.py](tests/test_evaluation.py) | `EvaluationRegressionTests`가 표준 사진 20장의 평가 결과와 밝기 요약을 기존 기록과 대조한다. |

분석 보고서와 판정에 사용한 그림은 `reports/`에 있다. 실행 시 생성되는 스캔본과 평가 결과는 기본적으로 `outputs/`에 저장된다.
