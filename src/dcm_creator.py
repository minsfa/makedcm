"""메인 DCM Creator 클래스 - XML + RAW → DCM 변환."""

import logging
from pathlib import Path
from typing import List, Tuple

from .dicom_builder import DICOMBuilder
from .validator import PavelValidator, ValidationError
from .xml_parser import XMLParser

logger = logging.getLogger("DCMCreator")


class DCMCreator:
    """DCM Creator 메인 클래스 - Pavel 검증 기준 준수."""

    def __init__(self, validate: bool = True):
        """초기화.

        Args:
            validate: Pavel 검증 수행 여부
        """
        self.parser = XMLParser()
        self.validator = PavelValidator()
        self.validate_enabled = validate

    def create(self, xml_file: str, raw_file: str, output_file: str) -> bool:
        """DCM 파일 생성.

        Args:
            xml_file: XML 메타데이터 파일 경로
            raw_file: RAW 픽셀 데이터 파일 경로
            output_file: 출력 DCM 파일 경로

        Returns:
            성공 시 True, 실패 시 False
        """
        try:
            # [1/5] XML 파싱
            logger.info("[1/5] XML 파일 파싱 중: %s", xml_file)
            tags = self.parser.parse(xml_file)
            logger.info("  -> %d개의 유효한 DICOM 태그 발견", len(tags))

            # [2/5] Pavel 검증
            if self.validate_enabled:
                logger.info("[2/5] Pavel 검증 기준에 따른 태그 검증 중...")
                errors, warnings = self.validator.validate(tags)
                if errors:
                    for e in errors:
                        logger.error("  ❌ %s: %s", e.tag, e.message)
                    raise ValueError(f"검증 실패: {len(errors)}개 오류")
                if warnings:
                    for w in warnings:
                        logger.warning("  ⚠ %s: %s", w.tag, w.message)
                logger.info("  ✅ 모든 검증 통과")
            else:
                logger.info("[2/5] 검증 건너뛰기 (--skip-validation)")

            # [3/5] RAW 파일 읽기
            logger.info("[3/5] RAW 파일 읽기 중: %s", raw_file)
            raw_path = Path(raw_file)
            if not raw_path.exists():
                raise FileNotFoundError(f"RAW 파일을 찾을 수 없습니다: {raw_file}")

            with open(raw_path, "rb") as f:
                pixel_data = f.read()

            expected_size = self._expected_pixel_size(tags)
            if expected_size and len(pixel_data) != expected_size:
                logger.warning(
                    "  ⚠ 픽셀 데이터 크기 불일치: 예상 %d, 실제 %d",
                    expected_size,
                    len(pixel_data),
                )
            else:
                logger.info("  -> %d bytes 읽음", len(pixel_data))

            # [4/5] DICOM Dataset 생성
            logger.info("[4/5] DICOM Dataset 생성 중...")
            builder = DICOMBuilder(tags, pixel_data)
            ds = builder.build()
            logger.info(
                "  - 이미지 크기: %d x %d, Pixel Data: %d bytes ✅",
                ds.Rows,
                ds.Columns,
                len(pixel_data),
            )

            # [5/5] DICOM 파일 저장
            logger.info("[5/5] DICOM 파일 저장 중: %s", output_file)
            builder.save(output_file)
            out_path = Path(output_file)
            logger.info("  -> 저장 완료! (%d bytes)", out_path.stat().st_size)

            return True

        except Exception as e:
            logger.error("DCM 생성 실패: %s", e)
            raise

    def _expected_pixel_size(self, tags: dict) -> int | None:
        """XML 태그 기반 예상 픽셀 데이터 크기 (bytes)."""
        rows_tag = 0x00280010
        cols_tag = 0x00280011
        bits_tag = 0x00280100
        if rows_tag in tags and cols_tag in tags and bits_tag in tags:
            try:
                rows = int(tags[rows_tag])
                cols = int(tags[cols_tag])
                bits = int(tags[bits_tag])
                return rows * cols * (bits // 8)
            except (ValueError, TypeError):
                pass
        return None

    def validate_only(
        self, xml_file: str
    ) -> Tuple[List[ValidationError], List[ValidationError]]:
        """XML 검증만 수행.

        Args:
            xml_file: XML 파일 경로

        Returns:
            (errors, warnings) 튜플
        """
        tags = self.parser.parse(xml_file)
        return self.validator.validate(tags)
