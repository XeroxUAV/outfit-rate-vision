import numpy as np
import pytest

from xerox_style_scan.core import Config
from xerox_style_scan.inference.llama_client import LocalVLM, ModelUnavailable


@pytest.mark.asyncio
async def test_offline_model_fails_safely() -> None:
    client = LocalVLM(
        Config(
            llama_base_url="http://127.0.0.1:1/v1",
            llama_health_url="http://127.0.0.1:1/health",
            model_timeout_seconds=0.2,
        )
    )
    try:
        with pytest.raises(ModelUnavailable):
            await client.analyze(np.ones((100, 100, 3), dtype=np.uint8) * 120)
    finally:
        await client.client.aclose()
