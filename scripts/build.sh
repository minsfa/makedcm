#!/bin/bash
# 빌드 스크립트

echo "Building Techvalley DCM Creator..."

# 테스트 실행
echo "Running tests..."
pytest tests/ -v

# 코드 포맷팅 체크
echo "Checking code formatting..."
black --check src/ tests/

# 타입 체크
echo "Running type checks..."
mypy src/

# 빌드
echo "Building package..."
python setup.py sdist bdist_wheel

echo "Build complete!"
