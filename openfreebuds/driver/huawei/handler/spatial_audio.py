import asyncio

from openfreebuds.driver.huawei.driver.generic import OfbDriverHandlerHuawei
from openfreebuds.driver.huawei.package import HuaweiSppPackage
from openfreebuds.utils import reverse_dict
from openfreebuds.utils.logger import create_logger

log = create_logger("OfbHuaweiExtendedFeaturesHandler")

CMD_EXTENDED_FEATURE = b"\x2b\xb4"
FEATURE_HEAD_MOTION = 0x0B
FEATURE_SPATIAL_AUDIO = 0x18


class OfbHuaweiExtendedFeaturesHandler(OfbDriverHandlerHuawei):
    """
    Unified handler for Huawei 0x2B/0xB4 extended feature commands:
    - Spatial audio mode (feature 0x18, param 2: 0=off, 1=head_tracking, 2=fixed)
    - Spatial audio scene (feature 0x18, param 3: 0=default, 1=audio_theater, 2=cinema, 3=concert_hall)
    - Head motion control (feature 0x0B, param 2: 0=off, 1=on)
    """

    handler_id = "extended_features"
    commands = [CMD_EXTENDED_FEATURE]
    properties = [
        ("sound", "spatial_audio_mode"),
        ("sound", "spatial_audio_scene"),
        ("config", "head_motion_control"),
    ]

    def __init__(
        self,
        w_spatial_audio: bool = True,
        w_spatial_scene: bool = False,
        w_head_motion: bool = True,
    ):
        self.w_spatial_audio = w_spatial_audio
        self.w_spatial_scene = w_spatial_scene
        self.w_head_motion = w_head_motion

        self.spatial_mode_options = {
            0: "off",
            2: "fixed",
            1: "head_tracking",
        }
        self.spatial_scene_options = {
            0: "default",
            1: "audio_theater",
            2: "cinema",
            3: "concert_hall",
        }

    async def on_init(self):
        if self.w_spatial_audio:
            await self._query_spatial_audio()
        if self.w_head_motion:
            await self._query_head_motion()

    async def _query_spatial_audio(self):
        pkg = HuaweiSppPackage(
            CMD_EXTENDED_FEATURE,
            [(1, bytes([FEATURE_SPATIAL_AUDIO])), (2, b""), (3, b"")],
            resp=CMD_EXTENDED_FEATURE,
        )
        resp = await self.driver.send_package(pkg)
        if resp is not None:
            await self.on_package(resp)

    async def _query_head_motion(self):
        pkg = HuaweiSppPackage(
            CMD_EXTENDED_FEATURE,
            [(1, bytes([FEATURE_HEAD_MOTION]))],
            resp=CMD_EXTENDED_FEATURE,
        )
        resp = await self.driver.send_package(pkg)
        if resp is not None:
            await self.on_package(resp)

    async def on_package(self, package: HuaweiSppPackage):
        feature_bytes = package.find_param(1)
        if len(feature_bytes) != 1:
            return
        feature = feature_bytes[0]

        if feature == FEATURE_SPATIAL_AUDIO and self.w_spatial_audio:
            mode_bytes = package.find_param(2)
            scene_bytes = package.find_param(3)
            new_props = {}
            if len(mode_bytes) == 1:
                mode_val = mode_bytes[0]
                new_props["spatial_audio_mode"] = self.spatial_mode_options.get(mode_val, "off")
                new_props["spatial_audio_mode_options"] = ",".join(self.spatial_mode_options.values())
            if self.w_spatial_scene and len(scene_bytes) == 1:
                scene_val = scene_bytes[0]
                new_props["spatial_audio_scene"] = self.spatial_scene_options.get(scene_val, "default")
                new_props["spatial_audio_scene_options"] = ",".join(self.spatial_scene_options.values())
            if new_props:
                await self.driver.put_property("sound", None, new_props, extend_group=True)

        elif feature == FEATURE_HEAD_MOTION and self.w_head_motion:
            val_bytes = package.find_param(2)
            if len(val_bytes) == 1:
                enabled = "true" if val_bytes[0] == 1 else "false"
                await self.driver.put_property("config", "head_motion_control", enabled)

    async def set_property(self, group: str, prop: str, value: str):
        if prop == "spatial_audio_mode" and self.w_spatial_audio:
            code = reverse_dict(self.spatial_mode_options)[value]
            pkg = HuaweiSppPackage.change_rq_nowait(
                CMD_EXTENDED_FEATURE,
                [(1, bytes([FEATURE_SPATIAL_AUDIO])), (2, bytes([code]))],
            )
            await self.driver.send_package(pkg)
            await asyncio.sleep(0.25)
            await self._query_spatial_audio()

        elif prop == "spatial_audio_scene" and self.w_spatial_scene:
            code = reverse_dict(self.spatial_scene_options)[value]
            pkg = HuaweiSppPackage.change_rq_nowait(
                CMD_EXTENDED_FEATURE,
                [(1, bytes([FEATURE_SPATIAL_AUDIO])), (3, bytes([code]))],
            )
            await self.driver.send_package(pkg)
            await asyncio.sleep(0.25)
            await self._query_spatial_audio()

        elif prop == "head_motion_control" and self.w_head_motion:
            enabled_byte = b"\x01" if value == "true" else b"\x00"
            pkg = HuaweiSppPackage.change_rq_nowait(
                CMD_EXTENDED_FEATURE,
                [(1, bytes([FEATURE_HEAD_MOTION])), (2, enabled_byte)],
            )
            await self.driver.send_package(pkg)
            await asyncio.sleep(0.25)
            await self._query_head_motion()
