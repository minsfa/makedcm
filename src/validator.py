"""Pavel 검증 규칙 모듈 - 180_500_N_8F.xml 표준 준수."""

import logging
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

logger = logging.getLogger("PavelValidator")

# DICOM 태그 (hex) -> 태그명 매핑 (검증 메시지용)
TAG_NAMES = {
    0x0020000E: "Series Instance UID",
    0x00187004: "Detector Type",
    0x00080022: "Acquisition Date",
    0x00080008: "Image Type",
    0x00280004: "Photometric Interpretation",
    0x00181152: "Exposure Current",
}


@dataclass
class ValidationError:
    """검증 오류/경고."""

    tag: str
    message: str
    severity: str  # 'error' or 'warning'


def _tag_hex_to_name(tag_hex: int) -> str:
    """태그 hex를 읽기 쉬운 이름으로."""
    return TAG_NAMES.get(tag_hex, f"(0x{tag_hex:08X})")


class PavelValidator:
    """Pavel 검증 기준 구현."""

    def check_series_uid(self, uid: str) -> bool:
        """Series Instance UID에 .S가 포함되면 False."""
        return ".S" not in uid and ".s" not in uid

    def check_detector_type(self, detector_type: str) -> bool:
        """Detector Type이 모두 대문자여야 함."""
        return detector_type == detector_type.upper() and detector_type.isalpha()

    def check_acquisition_date(self, date: str) -> bool:
        """날짜 형식 YYYYMMDD (8자리 숫자)."""
        return bool(re.match(r"^\d{8}$", date))

    def check_image_type(self, image_type: str) -> bool:
        """Image Type은 두 요소 이상 (\\ 또는 / 구분)."""
        if not image_type or not image_type.strip():
            return False
        parts = re.split(r"[\\/]", image_type.strip())
        return len([p for p in parts if p.strip()]) >= 2

    def check_photometric_interpretation(self, photometric: str) -> bool:
        """MONOCHROME2 철자 확인 (MONOCROME2 오타 아님)."""
        return photometric.strip() == "MONOCHROME2"

    def check_exposure_current(self, exposure: str) -> bool:
        """Exposure Current는 정수여야 함 (소수점 없음)."""
        try:
            val = float(exposure.strip())
            return val == int(val)
        except (ValueError, TypeError):
            return False

    def validate(
        self, tags: Dict[int, str]
    ) -> Tuple[List[ValidationError], List[ValidationError]]:
        """모든 Pavel 검증 규칙 적용.

        Args:
            tags: 태그 hex -> 값 딕셔너리

        Returns:
            (errors, warnings) 튜플
        """
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []

        # Series Instance UID (0020,000E)
        uid_tag = 0x0020000E
        if uid_tag in tags:
            if not self.check_series_uid(tags[uid_tag]):
                errors.append(
                    ValidationError(
                        _tag_hex_to_name(uid_tag),
                        f"Series Instance UID에 '.S'가 포함될 수 없습니다: {tags[uid_tag]}",
                        "error",
                    )
                )

        # Detector Type (0018,7004)
        det_tag = 0x00187004
        if det_tag in tags:
            if not self.check_detector_type(tags[det_tag]):
                errors.append(
                    ValidationError(
                        _tag_hex_to_name(det_tag),
                        f"Detector Type은 대문자여야 합니다: {tags[det_tag]}",
                        "error",
                    )
                )

        # Acquisition Date (0008,0022)
        date_tag = 0x00080022
        if date_tag in tags:
            if not self.check_acquisition_date(tags[date_tag]):
                errors.append(
                    ValidationError(
                        _tag_hex_to_name(date_tag),
                        f"Acquisition Date는 YYYYMMDD 형식이어야 합니다: {tags[date_tag]}",
                        "error",
                    )
                )

        # Image Type (0008,0008)
        img_type_tag = 0x00080008
        if img_type_tag in tags:
            if not self.check_image_type(tags[img_type_tag]):
                errors.append(
                    ValidationError(
                        _tag_hex_to_name(img_type_tag),
                        f"Image Type은 두 요소 이상 필요 (ORIGINAL\\PRIMARY 등): {tags[img_type_tag]}",
                        "error",
                    )
                )

        # Photometric Interpretation (0028,0004)
        photo_tag = 0x00280004
        if photo_tag in tags:
            if not self.check_photometric_interpretation(tags[photo_tag]):
                errors.append(
                    ValidationError(
                        _tag_hex_to_name(photo_tag),
                        f"Photometric Interpretation은 MONOCHROME2여야 합니다 (철자 확인): {tags[photo_tag]}",
                        "error",
                    )
                )

        # Exposure Current (0018,1152)
        exp_tag = 0x00181152
        if exp_tag in tags:
            if not self.check_exposure_current(tags[exp_tag]):
                errors.append(
                    ValidationError(
                        _tag_hex_to_name(exp_tag),
                        f"Exposure Current는 정수여야 합니다: {tags[exp_tag]}",
                        "error",
                    )
                )

        return errors, warnings
