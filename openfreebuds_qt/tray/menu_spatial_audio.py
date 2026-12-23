from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QWidget
from qasync import asyncSlot

from openfreebuds import IOpenFreebuds
from openfreebuds_qt.qt_i18n import get_spatial_audio_mode_names
from openfreebuds_qt.tray.menu_generic import OfbQtTrayMenuCommon


class OfbDeviceSpatialAudioTrayMenu(OfbQtTrayMenuCommon):
    def __init__(self, parent: QWidget, ofb: IOpenFreebuds):
        super().__init__(parent, ofb)

        self.mode_names = get_spatial_audio_mode_names()

        self.setTitle(self.tr("Spatial audio…"))
        self.mode_actions: dict[str, QAction] = {}
        for code, display_name in self.mode_names.items():
            self._add_mode_option(code, display_name)

    def on_update(self, sound: dict):
        mode = sound.get("spatial_audio_mode")
        options = sound.get("spatial_audio_mode_options", "")
        mode_options = options.split(",") if options else []

        for code, action in self.mode_actions.items():
            action.setVisible(code in mode_options)
            action.setChecked(code == mode)

    def _add_mode_option(self, code: str, display_name: str):
        @asyncSlot()
        async def _set_mode(_):
            await self.ofb.set_property("sound", "spatial_audio_mode", code)

        self.mode_actions[code] = self.add_item(
            text=display_name,
            callback=_set_mode,
            visible=False,
            checked=False,
        )
