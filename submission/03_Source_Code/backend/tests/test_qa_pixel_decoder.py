import numpy as np
import pytest

from app.tools.landsat.qa import cloud_qa_mask, decode_qa_pixel, valid_qa_mask


@pytest.mark.parametrize("bit", [0, 1, 2, 3, 4, 5])
def test_qa_cloud_mask_excludes_required_bits(bit: int) -> None:
    qa = np.array([0, 1 << bit], dtype=np.uint16)
    assert valid_qa_mask(qa).tolist() == [True, False]


def test_qa_water_policy_keeps_water() -> None:
    qa = np.array([1 << 7], dtype=np.uint16)
    decoded = decode_qa_pixel(qa)
    assert decoded["water"].item() is True
    assert valid_qa_mask(qa).item() is True


def test_clear_bit_is_decoded_but_not_required() -> None:
    qa = np.array([0, 1 << 6], dtype=np.uint16)
    assert decode_qa_pixel(qa)["clear"].tolist() == [False, True]
    assert valid_qa_mask(qa).tolist() == [True, True]


def test_cloud_fraction_mask_does_not_count_fill_or_snow() -> None:
    qa = np.array([1 << 0, 1 << 5, 1 << 3, 1 << 4], dtype=np.uint16)
    assert cloud_qa_mask(qa).tolist() == [False, False, True, True]
