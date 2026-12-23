from openfreebuds.driver.huawei.driver.generic import OfbDriverHuaweiGeneric
from openfreebuds.driver.huawei.handler import *


class OfbDriverHuawei7I(OfbDriverHuaweiGeneric):
    """
    HUAWEI FreeBuds 7i (product id 000163, BTFT0025)
    """
    def __init__(self, address):
        super().__init__(address)
        self._spp_service_port = 1
        self.handlers = [
            OfbHuaweiInfoHandler(),
            OfbHuaweiStateInEarHandler(),
            OfbHuaweiBatteryHandler(),
            OfbHuaweiAncHandler(w_cancel_lvl=True, w_cancel_dynamic=True, w_voice_boost=True),
            OfbHuaweiActionDoubleTapHandler(w_in_call=True),
            OfbHuaweiActionTripleTapHandler(w_known_only=True),
            OfbHuaweiActionLongTapSplitHandler(w_right=True),
            OfbHuaweiActionSwipeGestureHandler(),
            OfbHuaweiConfigAutoPauseHandler(),
            OfnHuaweiSoundQualityPreferenceHandler(),
            OfbHuaweiLowLatencyPreferenceHandler(),
            OfbHuaweiEqualizerPresetHandler(
                w_presets={
                    1: "default",
                    2: "hardbass",
                    3: "treble",
                    9: "voices",
                },
                w_fake_built_in=True,
                w_custom=True,
                w_custom_write_action=0,
            ),
            OfbHuaweiVoiceLanguageHandler(),
            OfbHuaweiDualConnectHandler(w_auto_connect=False),
            OfbHuaweiExtendedFeaturesHandler(
                w_spatial_audio=True,
                w_spatial_scene=False,
                w_head_motion=True,
            ),
        ]
