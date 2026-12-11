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

원본, 전처리, 엣지, 윤곽, 결과 창이 열린다. Contours 창에서 블러와 Canny 임계값을 조절한다. 블러 슬라이더 값이 n이면 커널 크기는 2n+1이다. `s`로 현재 결과를 `outputs/scans/`에 저장하고 `q` 또는 Esc로 종료한다.

창 없이 실행할 때는 저장 위치와 파라미터를 직접 지정할 수 있다.

```sh
python main.py "문서 사진.jpg" --no-gui --blur 5 --low 50 --high 150 -o outputs/scan.png
```

## 평가 재현

[표준 데이터 ZIP](https://download.codyssey.kr/cv19_test_images.zip)을 받아 아래 명령을 실행한다. 압축을 풀 필요는 없다.

```sh
python evaluate.py cv19_test_images.zip
```

`outputs/analysis/`에 기본·약한·강한 설정의 윤곽 및 스캔 비교표와 밝기 히스토그램이 생성된다. 비교표의 번호는 ZIP 수록 순서다. 사진별 촬영 조건과 성공 판정은 [분석 보고서](reports/report.md)에 정리했다.

## 파일 구조

| 경로 | 역할 |
|---|---|
| `main.py` | 이미지 입출력, CLI, OpenCV 창과 트랙바 |
| `scanner.py` | 전처리, 문서 윤곽 검출, 투시 보정, 적응형 이진화 |
| `evaluate.py` | 표준 이미지 20장에 대한 파라미터 비교와 밝기 분석 |
| `reports/` | 분석 보고서와 판정에 사용한 그림 |
| `outputs/` | 실행 시 생성되는 스캔본과 평가 이미지 |
