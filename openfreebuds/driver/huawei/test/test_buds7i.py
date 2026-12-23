"""Tests for HUAWEI FreeBuds 7i driver and 0x2B/0xB4 extended features."""

import pytest

from openfreebuds.driver import DEVICE_TO_DRIVER_MAP, is_device_supported
from openfreebuds.driver.huawei.driver.debug import FbDriverHuaweiGenericFixture
from openfreebuds.driver.huawei.driver.per_model.buds_7i import OfbDriverHuawei7I
from openfreebuds.driver.huawei.handler import OfbHuaweiExtendedFeaturesHandler


def test_driver_creation():
    d = OfbDriverHuawei7I("00:11:22:33:44:55")
    assert d._spp_service_port == 1

    handler_ids = [h.handler_id for h in d.handlers]
    expected_handlers = [
        "device_info",
        "battery",
        "anc_global",
        "config_sound_quality",
        "config_eq",
        "low_latency",
        "tws_in_ear",
        "gesture_double",
        "gesture_triple",
        "gesture_long_split",
        "gesture_swipe",
        "tws_auto_pause",
        "voice_language",
        "dual_connect",
        "extended_features",
    ]
    for handler_id in expected_handlers:
        assert handler_id in handler_ids, f"Missing handler: {handler_id}"


def test_device_supported():
    assert "HUAWEI FreeBuds 7i" in DEVICE_TO_DRIVER_MAP
    assert DEVICE_TO_DRIVER_MAP["HUAWEI FreeBuds 7i"] == OfbDriverHuawei7I
    assert is_device_supported("HUAWEI FreeBuds 7i") is True


@pytest.mark.asyncio
async def test_spatial_audio_and_head_motion():
    spatial_query = bytes.fromhex("5a000a002bb4010118020003009b3f")
    spatial_resp_fixed = bytes.fromhex("5a000c002bb40101180201020301003a2a")
    spatial_write_tracking = bytes.fromhex("5a0009002bb401011802010170cc")
    head_query = bytes.fromhex("5a0006002bb401010b289b")
    head_resp_off = bytes.fromhex("5a000f002bb401010b0201000301010401027d3a")
    head_write_on = bytes.fromhex("5a0009002bb401010b020101f0b7")

    driver = FbDriverHuaweiGenericFixture(
        handlers=[OfbHuaweiExtendedFeaturesHandler(w_spatial_audio=True, w_head_motion=True)],
        package_response_model={
            spatial_query: [spatial_resp_fixed],
            head_query: [head_resp_off],
        },
    )

    await driver.start()
    assert await driver.get_property("sound", "spatial_audio_mode") == "fixed"
    assert await driver.get_property("sound", "spatial_audio_mode_options") == "off,fixed,head_tracking"
    assert await driver.get_property("config", "head_motion_control") == "false"

    await driver.set_property("sound", "spatial_audio_mode", "head_tracking")
    await driver.set_property("config", "head_motion_control", "true")

    sent = [data for kind, data in driver.package_log if kind == "send"]
    assert spatial_write_tracking in sent
    assert head_write_on in sent
