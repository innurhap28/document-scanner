# A 3-1. 휴대폰으로 찍은 종이를 똑바르게 펴서 스캔하게 만들기⁠⁠⁠⁠⁠⁠⁠

## 디렉터리 구조

```text
document-scanner/
├── main.py             # 문서 스캐너 실행 진입점
├── scanner/            # 전처리, 윤곽선 검출, 투시 변환, 이진화 및 단계별 시각화 코드
├── analysis/           # 밝기 분포 분석 및 조건별 검출 성공률 평가 코드
├── data/
│   ├── images/         # 평가용 원본 이미지 20장
│   └── metadata/       # 이미지별 촬영 조건 기록 (조명, 각도, 배경)
├── outputs/
│   ├── scans/          # 변환된 스캔 이미지
│   └── analysis/       # 밝기 히스토그램, 성공률 표, 실패 사례 이미지
├── reports/            # 평가 결과와 실패 원인을 정리한 최종 분석 보고서
└── docs/
```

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
