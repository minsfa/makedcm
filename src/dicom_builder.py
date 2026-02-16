"""DICOM 파일 생성 모듈."""

import logging
import re
from pathlib import Path
from typing import Dict

import pydicom
from pydicom.datadict import dictionary_VR, dictionary_has_tag
from pydicom.dataset import Dataset, FileDataset, FileMetaDataset
from pydicom.tag import Tag
from pydicom.uid import ExplicitVRLittleEndian

logger = logging.getLogger("DICOMBuilder")

# DICOM 태그 hex -> (group, element) 튜플
SOP_CLASS_UID = "1.2.840.10008.5.1.4.1.1.1.1"  # Digital X-Ray Image Storage
TAG_SERIES_UID = 0x0020000E
TAG_IMAGE_TYPE = 0x00080008
TAG_EXPOSURE_CURRENT = 0x00181152
TAG_ROWS = 0x00280010
TAG_COLUMNS = 0x00280011
TAG_BITS_ALLOCATED = 0x00280100


def _hex_to_tag(tag_hex: int) -> Tag:
    """0x00080016 -> Tag(0x0008, 0x0016)."""
    group = (tag_hex >> 16) & 0xFFFF
    element = tag_hex & 0xFFFF
    return Tag(group, element)


def _get_vr(tag: Tag) -> str:
    """DICOM 태그의 VR 반환."""
    if dictionary_has_tag(tag):
        return dictionary_VR(tag)
    return "UN"


class DICOMBuilder:
    """DICOM 파일 빌더 - 태그와 픽셀 데이터로 DCM 생성."""

    def __init__(self, tags: Dict[int, str], pixel_data: bytes):
        """초기화.

        Args:
            tags: 태그 hex -> 값 딕셔너리
            pixel_data: RAW 픽셀 데이터 (바이트)
        """
        self.tags = tags
        self.pixel_data = pixel_data

    def build(self) -> Dataset:
        """DICOM Dataset 생성.

        Returns:
            완성된 pydicom Dataset
        """
        logger.info("DICOM Dataset 생성 중...")

        # FileMetaDataset (pydicom 3.x)
        file_meta = FileMetaDataset()
        file_meta.MediaStorageSOPClassUID = SOP_CLASS_UID
        file_meta.MediaStorageSOPInstanceUID = self.tags.get(
            0x00080018, pydicom.uid.generate_uid()
        )
        file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
        file_meta.ImplementationClassUID = pydicom.uid.generate_uid()

        # FileDataset (preamble 128 bytes)
        ds = FileDataset(
            "",
            {},
            preamble=b"\x00" * 128,
            file_meta=file_meta,
            is_implicit_VR=False,
            is_little_endian=True,
        )

        # 태그 추가 (PixelData 제외, 나중에 처리)
        pixel_tag_hex = 0x7FE00010
        rows = int(self.tags.get(TAG_ROWS, 0))
        columns = int(self.tags.get(TAG_COLUMNS, 0))
        bits_allocated = int(self.tags.get(TAG_BITS_ALLOCATED, 16))

        for tag_hex, value in self.tags.items():
            if tag_hex == pixel_tag_hex:
                continue

            tag = _hex_to_tag(tag_hex)
            vr = _get_vr(tag)

            # 특수 처리: Series UID - .S 제거
            if tag_hex == TAG_SERIES_UID:
                value = value.replace(".S", "").replace(".s", "")

            # 특수 처리: Image Type - 리스트로 (\ 또는 / 구분)
            if tag_hex == TAG_IMAGE_TYPE:
                parts = re.split(r"[\\/]", str(value).strip())
                value = [p.strip() for p in parts if p.strip()]

            # 특수 처리: Exposure Current - 정수
            if tag_hex == TAG_EXPOSURE_CURRENT:
                try:
                    value = int(float(value))
                except (ValueError, TypeError):
                    pass

            # 숫자 타입 처리
            if tag_hex in (TAG_ROWS, TAG_COLUMNS, TAG_BITS_ALLOCATED):
                try:
                    value = int(value)
                except (ValueError, TypeError):
                    pass

            # 실수 타입 (KVP, Pixel Spacing 등) - DS/IS VR만 변환
            float_tags = {
                0x00180060,  # KVP (DS)
                0x00181164,  # Imager Pixel Spacing (DS)
                0x00280030,  # Pixel Spacing (DS)
            }
            if tag_hex in float_tags:
                try:
                    value = float(value)
                except (ValueError, TypeError):
                    pass

            try:
                ds.add_new(tag, vr, value)
            except Exception as e:
                logger.warning("태그 %s 설정 스킵: %s", hex(tag_hex), e)

        # PixelData 추가
        ds.PixelData = self.pixel_data
        ds.PhotometricInterpretation = self.tags.get(0x00280004, "MONOCHROME2")
        ds.SamplesPerPixel = 1
        ds.BitsAllocated = bits_allocated
        ds.BitsStored = bits_allocated
        ds.HighBit = bits_allocated - 1
        ds.PixelRepresentation = 0  # unsigned
        ds.Rows = rows
        ds.Columns = columns
        ds.NumberOfFrames = 1

        logger.info("이미지 크기: %d x %d, Pixel Data: %d bytes", rows, columns, len(self.pixel_data))
        return ds

    def save(self, output_file: str) -> None:
        """DICOM 파일로 저장.

        Args:
            output_file: 출력 DCM 파일 경로
        """
        ds = self.build()
        path = Path(output_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        ds.save_as(path, enforce_file_format=True)
        logger.info("DICOM 파일 저장 완료: %s (%d bytes)", output_file, path.stat().st_size)
