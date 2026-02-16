# Techvalley DCM Creator

Pavel 검증 기준을 준수하는 XML to DICOM 변환 도구

## 빠른 시작

### 설치 (맥)

```bash
cd techvalley-dcm-creator

# 가상환경 생성 및 활성화
python3 -m venv venv
source venv/bin/activate

# 패키지 설치
pip install -r requirements.txt
pip install -e .
```

### 사용법

```bash
# DCM 파일 생성
dcm-creator create input.xml input.raw output.dcm

# XML 검증만 수행
dcm-creator validate input.xml

# 검증만 (DCM 생성 안 함)
dcm-creator create input.xml input.raw output.dcm --validate-only

# 검증 건너뛰기
dcm-creator create input.xml input.raw output.dcm --skip-validation

# 도움말
dcm-creator --help
```

### 맥 테스트

```bash
# 전체 테스트 실행
bash scripts/test_mac.sh

# 또는 수동 테스트
dcm-creator validate data/samples/180_500_N_8F.xml
dcm-creator create data/samples/180_500_N_8F.xml data/samples/sample.raw output.dcm
```

## 개발

### 테스트 실행

```bash
pytest tests/
```

### 코드 포맷팅

```bash
black src/ tests/
```

## 문서

- [API 문서](docs/API.md)
- [개발 가이드](docs/DEVELOPMENT.md)
- [Pavel 검증 기준](docs/PAVEL_VALIDATION.md)

## 라이선스

Techvalley 프로젝트
