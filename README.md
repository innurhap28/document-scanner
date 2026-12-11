# A 3-1. 휴대폰으로 찍은 종이를 똑바르게 펴서 스캔하게 만들기⁠⁠⁠⁠⁠⁠⁠

## 개발 환경 설정

Python 3.8 이상이 필요합니다. 프로젝트 루트에서 가상환경을 생성하고 활성화합니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell에서는 `py -3 -m venv .venv`로 생성하고 `.\.venv\Scripts\Activate.ps1`로 활성화합니다.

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

스캔 결과는 기본적으로 `outputs/scans/YYYY-MM-DD_HH-MM-SS/`에 저장한다. 폴더명은 실행 시점의 로컬 시각이며, 같은 초에 다시 실행하면 폴더명 끝에 `_01`, `_02`가 차례로 붙는다.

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

## 평가 재현

[표준 데이터 ZIP](https://download.codyssey.kr/cv19_test_images.zip)을 받아 아래 명령을 실행한다. 압축을 풀 필요는 없다.

```sh
python -m document_scanner.evaluate cv19_test_images.zip
```

`outputs/analysis/YYYY-MM-DD_HH-MM-SS/`에 기본·약한·강한 설정의 윤곽 및 스캔 비교표와 밝기 히스토그램이 생성된다. 평가 시 `--output`을 지정하면 해당 디렉터리 아래에 같은 규칙으로 실행 폴더를 만든다. 비교표의 번호는 ZIP 수록 순서다. 사진별 촬영 조건과 성공 판정은 [분석 보고서](reports/report.md)에 정리했다.

## 파일 구조

| 경로 | 역할 |
|---|---|
| `main.py` | CLI 인자 처리와 스캔 실행 흐름 |
| `document_scanner/image_io.py` | 이미지 읽기와 저장 |
| `document_scanner/output.py` | 실행별 결과 폴더 생성 |
| `document_scanner/preview.py` | OpenCV 미리보기 창, 트랙바와 키 입력 처리 |
| `document_scanner/scanner.py` | 전처리, 문서 윤곽 검출, 투시 보정, 적응형 이진화 |
| `document_scanner/evaluate.py` | 표준 이미지 20장에 대한 파라미터 비교와 밝기 분석 |
| `reports/` | 분석 보고서와 판정에 사용한 그림 |
| `outputs/` | 실행 시 생성되는 스캔본과 평가 이미지 |
