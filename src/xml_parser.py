"""XML 파싱 모듈 - DICOM 메타데이터 XML에서 태그 추출."""

import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict

logger = logging.getLogger("XMLParser")

# 제외할 값들 (대소문자 무관)
EXCLUDED_VALUES = {"", "none", "false"}


def _tag_str_to_hex(tag_str: str) -> int:
    """(0008,0016) 형식을 0x00080016 정수로 변환."""
    tag_str = tag_str.strip().strip("()")
    parts = tag_str.split(",")
    if len(parts) != 2:
        raise ValueError(f"Invalid tag format: {tag_str}")
    group = int(parts[0].strip(), 16)
    element = int(parts[1].strip(), 16)
    return (group << 16) | element


def _should_exclude(value: str) -> bool:
    """빈 값, NONE, FALSE 제외."""
    if value is None:
        return True
    v = str(value).strip()
    return not v or v.lower() in EXCLUDED_VALUES


class XMLParser:
    """DICOM XML 파서 - DicomMetadata 구조 파싱."""

    def parse(self, xml_file: str) -> Dict[int, str]:
        """XML 파일에서 DICOM 태그를 파싱.

        Args:
            xml_file: XML 파일 경로

        Returns:
            태그 hex 값 -> 문자열 값 딕셔너리
            예: {0x00080016: "1.2.840.10008.5.1.4.1.1.1.1"}

        Raises:
            FileNotFoundError: 파일이 없을 때
            ValueError: XML 형식 오류
        """
        path = Path(xml_file)
        if not path.exists():
            raise FileNotFoundError(f"XML 파일을 찾을 수 없습니다: {xml_file}")

        logger.info("XML 파일 파싱 중: %s", xml_file)

        tree = ET.parse(path)
        root = tree.getroot()

        if root.tag != "DicomMetadata":
            raise ValueError(f"루트 태그가 DicomMetadata가 아닙니다: {root.tag}")

        tags: Dict[int, str] = {}
        for dicom_tag in root.findall("DicomTag"):
            tag_elem = dicom_tag.find("Tag")
            value_elem = dicom_tag.find("Value")

            if tag_elem is None or value_elem is None:
                continue

            tag_str = tag_elem.text
            value = value_elem.text if value_elem.text else ""

            if not tag_str or _should_exclude(value):
                continue

            try:
                tag_hex = _tag_str_to_hex(tag_str)
                tags[tag_hex] = value.strip()
            except (ValueError, TypeError) as e:
                logger.warning("태그 파싱 스킵 (%s): %s", tag_str, e)
                continue

        logger.debug("%d개의 유효한 DICOM 태그 발견", len(tags))
        return tags

    def validate_structure(self, xml_file: str) -> bool:
        """XML 구조 검증 - 루트 태그 및 기본 구조 확인.

        Args:
            xml_file: XML 파일 경로

        Returns:
            구조가 유효하면 True

        Raises:
            FileNotFoundError: 파일이 없을 때
            ValueError: 구조 오류
        """
        path = Path(xml_file)
        if not path.exists():
            raise FileNotFoundError(f"XML 파일을 찾을 수 없습니다: {xml_file}")

        tree = ET.parse(path)
        root = tree.getroot()

        if root.tag != "DicomMetadata":
            raise ValueError(f"루트 태그가 DicomMetadata가 아닙니다: {root.tag}")

        return True
