"""Windows experimental GUI; no silent legacy download fallback."""
import os
import sys
import socket
import re
import psutil
from pathlib import Path
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox
from PySide6.QtGui import QIcon
from main import OmniLnk, ASSETS
from engine_v2.oape2 import download
from engine_v2.windows_transport import Interface

class Alpha(OmniLnk):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OmniLnk 2.0 Alpha")
        self.modebox.clear()
        self.modebox.addItems(["Intelligent Performance", "Extreme Performance", "Efficiency Mode"])
        self.modebox.setCurrentIndex(0)
        self.spin.setEnabled(False)
        self.testbtn.setEnabled(False)
        self.testbtn.setToolTip("Legacy speed test disabled in alpha")
        self.hardware = self.label("Hardware monitoring", "muted")
        self.hero.addWidget(self.hardware)
        self.expected = None
    def start(self):
        value, ok = QInputDialog.getText(self, "File integrity", "Expected SHA-256 (optional if server has strong ETag):")
        if not ok: return
        value = value.strip()
        if value and not re.fullmatch(r"[0-9a-fA-F]{64}", value):
            QMessageBox.warning(self, "OmniLnk", "Invalid SHA-256")
            return
        self.expected = value or None
        super().start()
    def update_controls(self):
        super().update_controls()
        self.spin.setEnabled(False)
        self.testbtn.setEnabled(False)
    def sample(self):
        super().sample()
        self.hardware.setText(f"System CPU {psutil.cpu_percent():.0f}% | RAM {psutil.virtual_memory().percent:.0f}% | Free disk {psutil.disk_usage(self.folder if os.path.isdir(self.folder) else str(Path.home())).free/1e9:.1f} GB")
    def live(self, rates):
        super().live(rates)
        self.improve.setText("Experimental aggregation • physical validation pending")

if __name__ == "__main__":
    if sys.platform != "win32": raise SystemExit("Windows only")
    app = QApplication(sys.argv)
    app.setApplicationName("OmniLnk Alpha")
    app.setWindowIcon(QIcon(str(ASSETS/"omnilnk.ico")))
    app.setStyle("Fusion")
    window = Alpha()
    window.show()
    sys.exit(app.exec())
