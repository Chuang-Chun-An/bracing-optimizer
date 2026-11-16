"""Matplotlib toolbar customized for the project preview."""

from __future__ import annotations

import math
from pathlib import Path

from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk


_OPEN_WINDOW_ICON = str(
    Path(__file__).resolve().parents[3] / "picture" / "preview_popout.png"
)


class PreviewNavigationToolbar(NavigationToolbar2Tk):
    """現場圖面只保留全圖與匯出；滑鼠互動由共用控制器處理。"""

    toolitems = (
        ("全圖", "回到完整圖面", "home", "home"),
        ("儲存", "儲存圖片", "filesave", "save_figure"),
    )

    def __init__(
        self,
        canvas,
        window=None,
        *,
        pack_toolbar=True,
        export_callback=None,
        zoom_getter=None,
        open_window_callback=None,
    ):
        self.export_callback = export_callback
        self.zoom_getter = zoom_getter
        self.open_window_callback = open_window_callback
        if open_window_callback is not None:
            self.toolitems = (
                *type(self).toolitems,
                ("另開視窗", "另開大型預覽視窗", "preview_popout", "open_window"),
            )
        self._zoom_percent = 100.0
        self._base_message = ""
        self._preview_after_idle_id = None
        self._preview_disposed = False
        super().__init__(canvas, window, pack_toolbar=pack_toolbar)

    def _Button(self, text, image_file, toggle, command):
        if text == "另開視窗":
            # Supply our asset directly after Matplotlib resolves its built-in icons.
            image_file = _OPEN_WINDOW_ICON
        return super()._Button(text, image_file, toggle, command)

    @staticmethod
    def _format_zoom_percent(percent):
        if math.isclose(percent, round(percent), abs_tol=0.05):
            return f"{int(round(percent))}%"
        return f"{percent:.1f}%"

    def set_zoom_percent(self, percent):
        self._zoom_percent = float(percent)
        self._refresh_message()

    def sync_zoom_display(self):
        if self._preview_disposed:
            return
        if self.zoom_getter is not None:
            self.set_zoom_percent(self.zoom_getter())

    def set_message(self, message):
        self._base_message = message
        self._refresh_message()

    def _refresh_message(self):
        percent = self._zoom_percent
        if self.zoom_getter is not None:
            percent = float(self.zoom_getter())
            self._zoom_percent = percent
        zoom_text = self._format_zoom_percent(percent)
        prefix = f"{self._base_message}   " if self._base_message else ""
        if hasattr(self, "message"):
            self.message.set(f"{prefix}倍率={zoom_text}")

    def home(self, *args):
        if self._preview_disposed:
            return None
        super().home(*args)
        self.cancel_preview_callbacks()
        self._preview_after_idle_id = self.after_idle(self._sync_zoom_after_idle)

    def _sync_zoom_after_idle(self):
        self._preview_after_idle_id = None
        self.sync_zoom_display()

    def cancel_preview_callbacks(self):
        after_id = self._preview_after_idle_id
        self._preview_after_idle_id = None
        if after_id is None:
            return
        try:
            self.after_cancel(after_id)
        except Exception:
            pass

    def destroy(self):
        self._preview_disposed = True
        self.cancel_preview_callbacks()
        self.export_callback = None
        self.zoom_getter = None
        self.open_window_callback = None
        return super().destroy()

    def pan(self, *args):
        """Left-button pan is intentionally disabled; middle drag owns Pan."""

        return None

    def zoom(self, *args):
        """Rectangle zoom is disabled so the left button always means Select."""

        return None

    def save_figure(self, *args):
        if self.export_callback is not None:
            return self.export_callback()
        return super().save_figure(*args)

    def open_window(self, *args):
        if self.open_window_callback is not None:
            return self.open_window_callback()
        return None
