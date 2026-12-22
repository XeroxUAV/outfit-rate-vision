import numpy as np

from xerox_style_scan.perception.image_quality import assess_image


def test_blank_and_missing_frames_rejected() -> None:
    assert not assess_image(np.zeros((100, 100, 3), dtype=np.uint8)).acceptable
    assert not assess_image(np.array([])).acceptable
