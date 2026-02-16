#!/bin/bash
# 맥에서 DCM Creator 테스트 스크립트

set -e
cd "$(dirname "$0")/.."

echo "=========================================="
echo "DCM Creator 맥 테스트"
echo "=========================================="

# venv 활성화
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "venv가 없습니다. 먼저 다음을 실행하세요:"
    echo "  python3 -m venv venv"
    echo "  source venv/bin/activate"
    echo "  pip install -r requirements.txt"
    echo "  pip install -e ."
    exit 1
fi

echo ""
echo "1. XML 검증 테스트"
dcm-creator validate data/samples/180_500_N_8F.xml

echo ""
echo "2. 소형 DCM 생성 테스트 (10x10)"
dcm-creator create data/samples/test_small.xml data/samples/test_small.raw /tmp/test_small.dcm
echo "   생성됨: /tmp/test_small.dcm"

echo ""
echo "3. 표준 DCM 생성 테스트 (3720x3740)"
dcm-creator create data/samples/180_500_N_8F.xml data/samples/sample.raw /tmp/output_standard.dcm
echo "   생성됨: /tmp/output_standard.dcm"

echo ""
echo "4. DCM 파일 읽기 검증"
python3 -c "
import pydicom
ds = pydicom.dcmread('/tmp/output_standard.dcm')
print('   Patient Name:', ds.get('PatientName', 'N/A'))
print('   Rows x Columns:', ds.Rows, 'x', ds.Columns)
print('   Pixel Data:', f'{len(ds.PixelData):,}', 'bytes')
"

echo ""
echo "=========================================="
echo "✅ 모든 테스트 통과!"
echo "=========================================="
