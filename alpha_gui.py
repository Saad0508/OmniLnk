"""Windows experimental GUI; no silent legacy download fallback."""
import os
import sys
import subprocess
import json
import re
import psutil
from pathlib import Path
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox
from PySide6.QtGui import QIcon
from main import OmniLnk, ASSETS
from engine_v2.oape2 import download
from engine_v2.windows_transport import Interface

def resolve_adapters(selected):
    command = 'Get-NetIPAddress -AddressFamily IPv4 | Select-Object InterfaceAlias,InterfaceIndex,IPAddress | ConvertTo-Json -Compress'
    raw = subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',command], creationflags=0x08000000, timeout=20)
    rows = json.loads(raw)
    if isinstance(rows, dict): rows = [rows]
    result = []
    for n in selected:
        matches = [r for r in rows if r['IPAddress']==n['ip'] and r['InterfaceAlias'].casefold()==n['name'].casefold()]
        if len(matches)!=1: raise OSError(f"Cannot resolve Windows adapter {n['name']}; refresh networks")
        result.append(Interface(n['name'],int(matches[0]['InterfaceIndex']),n['ip']))
    if not result: raise ValueError('Select an active IPv4 adapter')
    return result

class Alpha(OmniLnk):
    data_name = 'OmniLnk Alpha'
    def run_transfer(self,url,dest,ips,weights):
        selected=[n for n,b,_,_ in self.rows if n['ip'] in ips]
        adapters=resolve_adapters(selected)
        if len({i.name for i in adapters}) != len(adapters): raise ValueError('Select one IPv4 address per adapter')
        mode=self.mode
        workers, maximum = {'Extreme Performance':(16,32),'Efficiency Mode':(2,4)}.get(mode,(4,16))
        workers=max(workers,len(adapters)); maximum=max(maximum,workers)
        def sample(s):
            counts={i.address:s['adapter_bytes'].get(i.name,0) for i in adapters}
            self.events.put(('progress',s['bytes'],s['total'],0,counts))
            self.events.put(('transfer_status',f"{'Compatibility mode' if s['workers']==1 else 'OAPE2'} · {s['workers']} workers · {s['buffer']//1024} KiB buffer"))
        result=download(url,dest,self.expected,workers=workers,max_workers=maximum,interfaces=adapters,on_sample=sample,cancel=self.cancel,pause=self.pause)
        self.events.put(('progress',result['bytes'],result['bytes'],0,{i.address:result['adapter_bytes'].get(i.name,0) for i in adapters}))
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OmniLnk 2.0 Alpha 3")
        self.modebox.clear()
        self.modebox.addItems(["Intelligent Performance", "Extreme Performance", "Efficiency Mode"])
        self.modebox.setCurrentIndex(0)
        self.spin.setEnabled(False)
        self.testbtn.setEnabled(False)
        self.testbtn.setToolTip("Legacy speed test disabled in alpha")
        self.hardware = self.label("Hardware monitoring", "muted")
        self.hero.addWidget(self.hardware)
        self.expected = None
        self.checksum_action = self.menuBar().addMenu('Advanced').addAction('Expected SHA-256…')
        self.checksum_action.triggered.connect(self.set_checksum)
    def set_checksum(self):
        value, ok = QInputDialog.getText(self, "File integrity", "Expected SHA-256 (optional; blank clears it):")
        if not ok: return
        value = value.strip()
        if value and not re.fullmatch(r"[0-9a-fA-F]{64}", value):
            QMessageBox.warning(self, "OmniLnk", "Invalid SHA-256")
            return
        self.expected = value or None
    def start(self):
        super().start()
    def update_controls(self):
        super().update_controls()
        self.spin.setEnabled(False)
        self.testbtn.setEnabled(False)
    def sample(self):
        super().sample()
        if not hasattr(self,'hardware'): return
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
