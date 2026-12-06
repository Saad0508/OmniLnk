import os, sys, shutil, time, json, math, threading, queue
from pathlib import Path
from urllib.parse import urlsplit, unquote
from PySide6.QtCore import Qt, QTimer, QUrl, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QPainterPath, QDesktopServices, QIcon, QPixmap, QShortcut, QKeySequence
from PySide6.QtWidgets import *
from connection_manager import get_active_ipv4_interfaces
from downloader import download, pool
from speed_meter import SpeedMeter

ASSETS = Path(__file__).resolve().parent / "assets"

def duration(s):
    h,r=divmod(max(0,math.ceil(s)),3600); m,s=divmod(r,60)
    return f'{h}h {m:02d}m {s:02d}s' if h else f'{m}m {s:02d}s'

class TaskbarProgress:
    """Best-effort native Windows taskbar integration, on the Qt GUI thread."""
    def __init__(self):
        self.ptr=None; self.ole=None; self.initialized=False; self.last=None
    def open(self):
        if sys.platform!='win32': return False
        import ctypes as c
        from ctypes import wintypes as w
        import uuid
        class GUID(c.Structure):
            _fields_=[('bytes',c.c_ubyte*16)]
        def guid(value): return GUID.from_buffer_copy(uuid.UUID(value).bytes_le)
        # WinDLL preserves HRESULT values instead of raising automatically.
        self.ole=c.WinDLL('ole32')
        self.ole.CoInitializeEx.argtypes=[c.c_void_p,w.DWORD]
        self.ole.CoInitializeEx.restype=c.c_long
        hr=self.ole.CoInitializeEx(None,2)
        if hr<0: return False
        self.initialized=True
        self.ole.CoCreateInstance.argtypes=[c.POINTER(GUID),c.c_void_p,w.DWORD,c.POINTER(GUID),c.POINTER(c.c_void_p)]
        self.ole.CoCreateInstance.restype=c.c_long
        ptr=c.c_void_p()
        hr=self.ole.CoCreateInstance(c.byref(guid('56FDF344-FD6D-11d0-958A-006097C9A090')),None,1,c.byref(guid('EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF')),c.byref(ptr))
        if hr<0 or not ptr.value: self.close(); return False
        self.ptr=ptr
        if self.call(3,c.c_long,())<0: self.close(); return False
        return True
    def call(self,index,result,types,*args):
        import ctypes as c
        table=c.cast(self.ptr,c.POINTER(c.POINTER(c.c_void_p))).contents
        return c.WINFUNCTYPE(result,c.c_void_p,*types)(table[index])(self.ptr,*args)
    def update(self,hwnd,state,value=0):
        if sys.platform!='win32': return
        try:
            import ctypes as c
            from ctypes import wintypes as w
            key=(hwnd,state,value)
            if key==self.last:return
            if not self.ptr and not self.open():return
            if self.call(10,c.c_long,(w.HWND,w.DWORD),hwnd,state)<0:return
            if state in (2,4,8):
                if self.call(9,c.c_long,(w.HWND,c.c_ulonglong,c.c_ulonglong),hwnd,max(0,min(1000,value)),1000)<0:return
            self.last=key
        except Exception:
            self.close()
    def close(self):
        import ctypes as c
        if self.ptr:
            try:self.call(2,c.c_ulong,())
            except Exception:pass
            self.ptr=None
        if self.initialized:
            self.ole.CoUninitialize(); self.initialized=False
        self.last=None

class Graph(QWidget):
    def __init__(self):
        super().__init__(); self.values=[0]*60; self.setMinimumHeight(35); self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); w=self.width(); h=self.height(); peak=max(1,max(self.values))*1.1
        path=QPainterPath(); path.moveTo(0,h-3-self.values[0]/peak*(h-6))
        for i,v in enumerate(self.values): path.lineTo(i*w/59,h-3-v/peak*(h-6))
        area=QPainterPath(path); area.lineTo(w,h); area.lineTo(0,h); area.closeSubpath(); p.fillPath(area,QColor(59,130,246,30)); p.setPen(QPen(QColor('#3976ed'),2)); p.drawPath(path)

class OmniLnk(QMainWindow):
    data_name='OmniLnk'
    def __init__(self):
        super().__init__(); self.setWindowTitle('OmniLnk | Download manager'); self.resize(1060,740); self.setMinimumSize(620,440)
        self.data=(Path.home()/'Library'/'Application Support'/'OmniLnk' if sys.platform=='darwin' else Path(os.getenv('LOCALAPPDATA',str(Path.home())))/self.data_name); self.data.mkdir(parents=True,exist_ok=True)
        legacy=self.data.with_name('BondX')
        for name in ('settings.json','history.json'):
            if not (self.data/name).exists() and (legacy/name).is_file():
                try: shutil.copy2(legacy/name,self.data/name)
                except OSError: pass
        self.settings=self.load('settings.json',{}); self.records=self.load('history.json',[]); self.folder=self.settings.get('folder',str(Path.home()/'Downloads')); self.dark=bool(self.settings.get('dark',False)); self.workers=max(1,min(8,int(self.settings.get('workers',2))))
        self.mode=self.settings.get('mode','Maximum Performance'); self.priorities=self.settings.get('priorities',{}); self.taskbar=TaskbarProgress(); self.taskbar_failed=False; self.events=queue.Queue(); self.cancel=threading.Event(); self.pause=threading.Event(); self.busy=False; self.testing=False; self.rows=[]; self.bench={}; self.counts={}; self.prev={}; self.speed_meter=SpeedMeter(); self.total=None; self.received=0; self.smooth=None; self.dest=''; self.closing=False
        root=QWidget(); self.setCentralWidget(root); outer=QVBoxLayout(root); outer.setContentsMargins(12,10,12,10); outer.setSpacing(8)
        header=QHBoxLayout(); logo=QLabel(); logo.setPixmap(QPixmap(str(ASSETS/'omnilnk.png')).scaled(40,40,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)); header.addWidget(logo); brand=QVBoxLayout(); brand.setSpacing(0); brand.addWidget(self.label('OmniLnk','brand')); brand.addWidget(self.label('Multiple connections. One powerful link.','muted')); header.addLayout(brand); header.addStretch(); self.themebtn=self.button('Switch theme',self.toggle_theme); header.addWidget(self.themebtn); outer.addLayout(header)
        body=QHBoxLayout(); outer.addLayout(body,1); self.sidebar=QWidget(); nav=QVBoxLayout(self.sidebar); nav.setContentsMargins(0,0,0,0); body.addWidget(self.sidebar); self.nav=[]; self.stack=QStackedWidget(); self.nav_titles=['Overview','Downloads','Networks','Settings']; self.nav_icons=['SP_ComputerIcon','SP_ArrowDown','SP_DriveNetIcon','SP_FileDialogDetailedView']; self.sidebar_open=bool(self.settings.get('sidebar_open',True)); self.sidebtn=self.button('☰',self.toggle_sidebar); nav.addWidget(self.sidebtn); self.shortcut=QShortcut(QKeySequence('Ctrl+B'),self); self.shortcut.activated.connect(self.toggle_sidebar); content=QVBoxLayout(); body.addLayout(content,1)
        for i,title in enumerate(['Overview','Downloads','Networks','Settings']):
            b=self.button(title,lambda checked=False,i=i:self.page(i)); b.setCheckable(True); b.setProperty('nav',True); self.nav.append(b); nav.addWidget(b)
        nav.addStretch(); self.apply_sidebar()
        self.splitter=QSplitter(Qt.Orientation.Vertical); content.addWidget(self.splitter,1); hero_container=QWidget(); hero_layout=QVBoxLayout(hero_container); hero_layout.setContentsMargins(0,0,0,0); self.splitter.addWidget(hero_container); self.hero=self.card(hero_layout); self.hero_container=hero_container; top=QHBoxLayout(); top.addWidget(self.label('Combined download speed','muted'),1); self.graphbtn=self.button('Hide graph',self.toggle_graph); top.addWidget(self.graphbtn); self.hero.addLayout(top); self.speed=self.label('0.00 MB/s','hero'); self.hero.addWidget(self.speed); self.rate=self.label('0.0 Mbps · Combined live transfer','muted'); self.hero.addWidget(self.rate); self.graph=Graph(); self.hero.addWidget(self.graph); self.improve=self.label('Test networks to compare speeds','muted'); self.hero.addWidget(self.improve); self.splitter.addWidget(self.stack); self.splitter.setStretchFactor(1,1); self.splitter.setChildrenCollapsible(False); self.splitter.setSizes(self.settings.get('split_sizes',[150,350])); self.splitter.splitterMoved.connect(lambda *_:self.prefs()); self.graph.setVisible(bool(self.settings.get('graph_visible',True))); self.graphbtn.setText('Hide graph' if self.settings.get('graph_visible',True) else 'Show graph'); dash=self.scrollpage()
        bar=QHBoxLayout(); bar.addWidget(self.label('Your connections','heading')); bar.addStretch(); self.refreshbtn=self.button('Refresh',self.refresh); self.testbtn=self.button('Test speed',self.test); bar.addWidget(self.refreshbtn); bar.addWidget(self.testbtn); dash.addLayout(bar); self.modebox=QComboBox(); self.modebox.addItems(['Maximum Performance','Custom Priority','Data Saver','Failover Mode']); self.modebox.setCurrentText(self.mode); self.modebox.currentTextChanged.connect(self.set_mode); dash.addWidget(self.modebox)
        self.netbox=QWidget(); self.netlayout=QGridLayout(self.netbox); self.netlayout.setContentsMargins(0,0,0,0); self.netlayout.setSpacing(8); self.netlayout.setColumnStretch(0,1); self.netlayout.setColumnStretch(1,1); dash.addWidget(self.netbox); self.netbox.setVisible(bool(self.settings.get('net_visible',True))); bar.addWidget(self.button('Toggle cards',self.toggle_cards))
        form=self.card(dash); form.addWidget(self.label('New download','heading')); line=QHBoxLayout(); self.url=QLineEdit(); self.url.setPlaceholderText('Paste a direct HTTP or HTTPS download link'); line.addWidget(self.url,1); line.addWidget(self.button('Paste',lambda:self.url.setText(QApplication.clipboard().text().strip()))); form.addLayout(line); line=QHBoxLayout(); self.folderlabel=self.label(self.folder,'muted'); self.folderlabel.setWordWrap(True); line.addWidget(self.folderlabel,1); self.browse=self.button('Browse',self.choose_folder); line.addWidget(self.browse); line.addWidget(self.button('Open folder',self.open_folder)); form.addLayout(line); dash.addStretch()
        hist=self.scrollpage(); hist.addWidget(self.label('Download history','heading')); self.table=QTableWidget(0,3); self.table.setHorizontalHeaderLabels(['File','Status','Date']); self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setShowGrid(False); self.table.setMinimumHeight(220); hist.addWidget(self.table); hist.addWidget(self.button('Open selected file folder',self.open_record)); hist.addStretch()
        net=self.scrollpage(); net.addWidget(self.label('Network details','heading')); self.netdetails=self.label('','muted'); self.netdetails.setWordWrap(True); net.addWidget(self.netdetails); net.addWidget(self.button('Return to network controls',lambda:self.page(0))); net.addStretch()
        settings=self.scrollpage(); c=self.card(settings); c.addWidget(self.label('Appearance and downloads','heading')); self.darkcheck=QCheckBox('Dark mode'); self.darkcheck.setChecked(self.dark); self.darkcheck.toggled.connect(self.set_dark); c.addWidget(self.darkcheck); c.addWidget(self.label('Maximum workers per network (1–8)','muted')); self.spin=QSpinBox(); self.spin.setRange(1,8); self.spin.setValue(self.workers); self.spin.valueChanged.connect(self.set_workers); c.addWidget(self.spin); c.addWidget(self.button('Choose download folder',self.choose_folder)); c.addWidget(self.button('Reset dashboard layout',self.reset_layout)); settings.addStretch()
        # Fixed transfer panel outside the scrollable pages.
        foot=self.card(outer); line=QHBoxLayout(); self.status=self.label('Ready','heading'); line.addWidget(self.status,1); self.percent=self.label('0%','accent'); line.addWidget(self.percent); foot.addLayout(line); self.file=self.label('No file selected','muted'); self.file.setWordWrap(True); foot.addWidget(self.file); self.progress=QProgressBar(); self.progress.setRange(0,1000); self.progress.setTextVisible(False); foot.addWidget(self.progress)
        line=QHBoxLayout(); self.detail=self.label('0.00 MB','accent'); self.eta=self.label('Remaining: —','accent'); self.elapsed=self.label('Elapsed: 0s','muted'); line.addWidget(self.detail,1); line.addWidget(self.eta); line.addWidget(self.elapsed); foot.addLayout(line)
        line=QHBoxLayout(); self.startbtn=self.button('Start download',self.start,'primary'); self.pausebtn=self.button('Pause',self.toggle_pause); self.cancelbtn=self.button('Cancel',self.cancel_download,'danger'); line.addWidget(self.startbtn,1); line.addWidget(self.pausebtn); line.addWidget(self.cancelbtn); foot.addLayout(line)
        self.apply_theme(); self.page(0); self.refresh(); self.update_controls(); self.fill_history(); self.timer=QTimer(self); self.timer.timeout.connect(self.poll); self.timer.timeout.connect(self.sync_taskbar); self.timer.start(50); self.sampler=QTimer(self); self.sampler.timeout.connect(self.sample); self.sampler.start(250)
    def label(self,text,role=''):
        w=QLabel(text); w.setTextFormat(Qt.TextFormat.PlainText); w.setProperty('role',role); return w
    def button(self,text,fn,role=''):
        b=QPushButton(text); b.setProperty('role',role); b.setCursor(Qt.CursorShape.PointingHandCursor); b.clicked.connect(fn); return b
    def card(self,parent):
        w=QFrame(); w.setObjectName('card'); l=QVBoxLayout(w); l.setContentsMargins(10,8,10,8); l.setSpacing(5); parent.addWidget(w); return l
    def scrollpage(self):
        s=QScrollArea(); s.setWidgetResizable(True); s.setFrameShape(QFrame.Shape.NoFrame); s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(0,0,8,0); l.setSpacing(12); s.setWidget(w); self.stack.addWidget(s); return l
    def page(self,i):
        self.stack.setCurrentIndex(i); self.hero_container.setVisible(i==0)
        for j,b in enumerate(self.nav): b.setChecked(i==j)
    def load(self,n,d):
        try: return json.loads((self.data/n).read_text(encoding='utf8'))
        except (OSError,ValueError): return d
    def save(self,n,v):
        try:
            p=self.data/n; t=p.with_suffix('.tmp'); t.write_text(json.dumps(v,indent=2),encoding='utf8'); t.replace(p)
        except OSError: self.status.setText('Could not save local preferences')
    def prefs(self):
        self.settings.update(mode=self.mode,priorities=self.priorities,folder=self.folder,dark=self.dark,workers=self.workers,sidebar_open=self.sidebar_open,split_sizes=self.splitter.sizes() if self.stack.currentIndex()==0 else self.settings.get('split_sizes',[150,350]),graph_visible=not self.graph.isHidden(),net_visible=not self.netbox.isHidden())
        self.save('settings.json',self.settings)
    def apply_sidebar(self):
        self.sidebar.setFixedWidth(170 if self.sidebar_open else 48)
        for b,title,icon in zip(self.nav,self.nav_titles,self.nav_icons):
            b.setIcon(self.style().standardIcon(getattr(QStyle.StandardPixmap,icon))); b.setText(title if self.sidebar_open else ''); b.setToolTip(title)
        self.sidebtn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowLeft if self.sidebar_open else QStyle.StandardPixmap.SP_ArrowRight)); self.sidebtn.setText(''); self.sidebtn.setToolTip('Collapse sidebar' if self.sidebar_open else 'Expand sidebar')
    def toggle_sidebar(self):
        self.sidebar_open=not self.sidebar_open; self.apply_sidebar(); self.prefs()
    def toggle_graph(self):
        visible=self.graph.isHidden(); self.graph.setVisible(visible); self.graphbtn.setText('Hide graph' if visible else 'Show graph'); self.prefs()
    def toggle_cards(self):
        self.netbox.setVisible(self.netbox.isHidden()); self.prefs()
    def reset_layout(self):
        self.sidebar_open=True; self.apply_sidebar(); self.graph.show(); self.graphbtn.setText('Hide graph'); self.netbox.show(); self.splitter.setSizes([150,350]); self.prefs()
    def set_mode(self,v): self.mode=v; self.update_controls(); self.prefs()
    def set_priority(self,name,v): self.priorities[name]=v; self.prefs()
    def set_workers(self,v): self.workers=v; self.prefs()
    def set_dark(self,v): self.dark=v; self.apply_theme(); self.prefs()
    def toggle_theme(self): self.darkcheck.setChecked(not self.dark)
    def apply_theme(self):
        bg,card,ink,muted,soft,accent=('#111827','#1f2937','#f1f5f9','#a8b6ca','#29374b','#8ab4ff') if self.dark else ('#f3f6fb','#ffffff','#18243a','#64748b','#e9eff8','#2563eb')
        self.setStyleSheet(f'''QWidget {{font-family: "Segoe UI"; font-size: 13px; color:{ink}; background:{bg};}} QFrame#card {{background:{card}; border:0; border-radius:16px;}} QFrame#card QLabel, QFrame#card QCheckBox {{background:transparent;}} QLabel[role="brand"] {{font-size:28px;font-weight:700;color:{accent};}} QLabel[role="hero"] {{font-size:38px;font-weight:700;color:{accent};}} QLabel[role="heading"] {{font-size:16px;font-weight:600;}} QLabel[role="muted"] {{color:{muted};}} QLabel[role="accent"] {{color:{accent};font-weight:600;}} QPushButton {{border:0;border-radius:9px;background:{soft};padding:7px 12px;font-weight:600;}} QPushButton:hover {{background:#c7d9f5;color:#18243a;}} QPushButton[role="primary"] {{background:#2563eb;color:white;}} QPushButton[role="danger"] {{color:#e05252;}} QPushButton[nav="true"] {{background:transparent;text-align:left;padding:7px 9px;}} QPushButton[nav="true"]:checked {{background:{soft};color:{accent};}} QPushButton:disabled {{color:{muted};background:{soft};}} QComboBox {{background:{soft};border:0;border-radius:8px;padding:7px 26px 7px 10px;min-height:18px;}} QComboBox::drop-down {{border:0;width:24px;}} QComboBox QAbstractItemView {{background:{card};border:0;selection-background-color:{soft};selection-color:{ink};outline:0;}} QComboBox:disabled {{color:{muted};background:{card};}} QSplitter::handle {{background:transparent;height:6px;}} QSplitter::handle:hover {{background:{soft};}} QLabel[role="networkSpeed"] {{font-size:22px;font-weight:700;color:{accent};}} QLineEdit,QSpinBox {{background:{soft};border:0;border-radius:9px;padding:10px;}} QProgressBar {{border:0;background:{soft};border-radius:5px;max-height:10px;min-height:10px;}} QProgressBar::chunk {{background:#3976ed;border-radius:5px;}} QScrollBar:vertical {{background:transparent;width:7px;margin:0;}} QScrollBar::handle:vertical {{background:#a8b6ca;border-radius:3px;min-height:24px;}} QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}} QTableWidget {{border:0;background:{card};}} QHeaderView::section {{background:{soft};border:0;padding:8px;}}''')
    def choose_folder(self):
        if self.busy or self.testing:return
        p=QFileDialog.getExistingDirectory(self,'Download folder',self.folder)
        if p:self.folder=p; self.folderlabel.setText(p); self.prefs()
    def open_folder(self,checked=False,path=None):
        p=path or self.folder
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(p)): QMessageBox.warning(self,'OmniLnk','Could not open folder.')
    def open_record(self):
        i=self.table.currentRow()
        if i>=0:self.open_folder(path=os.path.dirname(self.records[i]['path']))
    def fill_history(self):
        self.table.setRowCount(len(self.records))
        for i,r in enumerate(self.records):
            for j,k in enumerate(('file','status','date')):self.table.setItem(i,j,QTableWidgetItem(str(r.get(k,''))))
    def refresh(self):
        if self.busy or self.testing:return
        old={n['ip']:b.isChecked() for n,b,_,_ in self.rows}; self.rows=[]; self.bench={}
        while self.netlayout.count(): self.netlayout.takeAt(0).widget().deleteLater()
        for n in get_active_ipv4_interfaces():
            holder=QFrame(); holder.setObjectName('card'); c=QVBoxLayout(holder); c.setContentsMargins(12,10,12,10); c.setSpacing(5); self.netlayout.addWidget(holder,len(self.rows)//2,len(self.rows)%2); line=QHBoxLayout(); b=QPushButton(n['name']); b.setCheckable(True); b.setChecked(old.get(n['ip'],True)); b.setProperty('nav',True); line.addWidget(b,1); c.addLayout(line); live=self.label('0.00 MB/s','networkSpeed'); live.setWordWrap(True); c.addWidget(live); stats=self.label('Downloaded: 0 MB · Share: 0%','muted'); stats.setWordWrap(True); c.addWidget(stats); live.stats=stats; health=self.label('Idle','muted'); c.addWidget(health); live.health=health; status=self.label('Connected · internet not tested','muted'); c.addWidget(status); priority=QComboBox(); priority.setProperty('networkPriority',True); priority.setToolTip('Worker preference for the next download; Backup is not standby in this preview'); priority.setEnabled(self.mode=='Custom Priority' and not self.busy and not self.testing); priority.addItems(['High','Normal','Low','Backup']); priority.setCurrentText(self.priorities.get(n['name'],'Normal')); priority.currentTextChanged.connect(lambda v,name=n['name']:self.set_priority(name,v)); c.addWidget(priority); self.rows.append((n,b,status,live)); b.toggled.connect(lambda v,b=b,n=n:b.setText(('✓  ' if v else '○  ')+n['name'])); b.setText(('✓  ' if b.isChecked() else '○  ')+n['name'])
        if not self.rows:self.netlayout.addWidget(self.label('No active IPv4 connections found','muted'),0,0,1,2)
        self.update_details()
    def update_details(self): self.netdetails.setText('\n\n'.join(f"{n['name']} · {n['ip']}\n{s.text()}\n{l.text()}" for n,b,s,l in self.rows) or 'No active networks')
    def update_controls(self):
        idle=not(self.busy or self.testing)
        self.modebox.setEnabled(idle)
        for p in self.netbox.findChildren(QComboBox): p.setEnabled(idle and self.mode=='Custom Priority')
        for b in (self.startbtn,self.refreshbtn,self.testbtn,self.browse,self.spin,self.url):b.setEnabled(idle)
        for n,b,s,l in self.rows:b.setEnabled(idle)
        self.pausebtn.setEnabled(self.busy and not self.cancel.is_set()); self.cancelbtn.setEnabled(self.busy and not self.cancel.is_set())
    def test(self):
        selected=[n for n,b,s,l in self.rows if b.isChecked()]
        if not selected:return
        self.testing=True; self.update_controls(); self.status.setText('Testing networks… (10 MB each)')
        def work():
            for n in selected:
                p=pool(n['ip']); r=None; rate=None
                try:
                    t=time.monotonic(); r=p.request('GET','https://speed.cloudflare.com/__down?bytes=10000000',preload_content=False)
                    if r.status!=200:raise IOError()
                    count=0
                    while True:
                        chunk=r.read(262144)
                        if not chunk:break
                        count+=len(chunk)
                    rate=count*8/max(.01,time.monotonic()-t)/1e6
                except Exception:pass
                finally:
                    if r:r.close();r.release_conn()
                    p.clear()
                self.events.put(('test',n['ip'],rate))
            self.events.put(('tested',))
        threading.Thread(target=work,daemon=True).start()
    def run_transfer(self,url,dest,ips,weights):
        download(url,dest,ips,self.cancel,lambda *a:self.events.put(('progress',*a)),self.pause,self.workers,weights,status=lambda message:self.events.put(('transfer_status',message)))
    def start(self):
        ips=[n['ip'] for n,b,s,l in self.rows if b.isChecked()]; url=self.url.text().strip()
        if not ips or not url.startswith(('http://','https://')):return QMessageBox.information(self,'OmniLnk','Select a network and enter a direct HTTP/HTTPS link.')
        selected=[n for n,b,_,_ in self.rows if b.isChecked()]
        if self.mode=='Custom Priority':
            selected.sort(key=lambda n:['High','Normal','Low','Backup'].index(self.priorities.get(n['name'],'Normal')))
        if self.mode=='Data Saver':
            return QMessageBox.information(self,'OmniLnk','Data Saver is not available in this preview. Choose another mode.')
        if self.mode=='Failover Mode':
            return QMessageBox.information(self,'OmniLnk','Dedicated failover mode is not available in this preview. Choose another mode.')
        ips=[n['ip'] for n in selected]
        weights={n['ip']:{'High':self.workers,'Normal':max(1,(self.workers+1)//2),'Low':1,'Backup':1}[self.priorities.get(n['name'],'Normal')] for n in selected} if self.mode=='Custom Priority' else None
        name=os.path.basename(unquote(urlsplit(url).path)) or 'download.bin'; name=''.join(c if c not in '<>:"/\\|?*' and ord(c)>=32 else '_' for c in name)
        dest,_=QFileDialog.getSaveFileName(self,'Save download',os.path.join(self.folder,name))
        if not dest:return
        self.taskbar_failed=False; self.dest=dest; self.busy=True; self.cancel.clear(); self.pause.clear(); self.started=self.sampletime=time.monotonic(); self.paused_at=None; self.paused_total=0; self.counts=dict.fromkeys(ips,0); self.prev=self.counts.copy(); self.speed_meter.reset(self.sampletime,self.counts); self.total=None; self.received=0; self.smooth=None; self.graph.values=[0]*60; self.file.setText(os.path.basename(dest)); self.status.setText('Connecting…'); self.progress.setRange(0,0); self.percent.setText('—'); self.eta.setText('Remaining: calculating'); self.elapsed.setText('Elapsed: 0s'); self.detail.setText('0 MB'); self.update_controls(); self.page(0)
        def work():
            try:self.run_transfer(url,dest,ips,weights); self.events.put(('done',))
            except Exception as e:self.events.put(('error',type(e).__name__ + ': ' + str(e).splitlines()[0][:160]))
        threading.Thread(target=work,daemon=True).start()
    def toggle_pause(self):
        if self.pause.is_set():self.paused_total+=time.monotonic()-self.paused_at; self.paused_at=None; self.pause.clear(); self.speed_meter.reset(time.monotonic(),self.counts); self.pausebtn.setText('Pause'); self.status.setText('Downloading…')
        else:self.paused_at=time.monotonic(); self.pause.set(); self.pausebtn.setText('Resume'); self.status.setText('Paused')
    def cancel_download(self):self.cancel.set(); self.pause.clear(); self.status.setText('Cancelling…'); self.update_controls()
    def poll(self):
        for _ in range(500):
            try:e=self.events.get_nowait()
            except queue.Empty:break
            k=e[0]
            if k=='test':
                _,ip,r=e
                if r is None:self.bench.pop(ip,None)
                else:self.bench[ip]=r
                for n,b,s,l in self.rows:
                    if n['ip']==ip:s.setText(f'Online · tested {r:.1f} Mbps' if r is not None else 'Internet test failed')
                self.update_details()
            elif k=='tested':self.testing=False; self.status.setText('Network tests complete'); self.update_controls()
            elif k=='transfer_status':
                if self.busy and not self.cancel.is_set() and not self.pause.is_set(): self.status.setText(e[1]); self.status.setToolTip(e[1])
            elif k=='progress':
                _,self.received,self.total,_,self.counts=e; self.status.setText('Cancelling…' if self.cancel.is_set() else 'Paused' if self.pause.is_set() else 'Downloading…'); self.progress.setRange(0,1000 if self.total is not None else 0); pct=min(100,self.received*100/max(1,self.total)) if self.total is not None else None
                if pct is not None:self.progress.setValue(round(pct*10))
                self.percent.setText(f'{pct:.1f}%' if pct is not None else '—'); self.detail.setText(f'{self.received/1e6:.2f} MB'+(f' / {self.total/1e6:.2f} MB' if self.total is not None else '')); self.file.setText(os.path.basename(self.dest)+(f' · {self.total/1e6:.1f} MB' if self.total is not None else ' · size unknown'))
            elif k in ('done','error'):
                self.sample(); self.busy=False; self.pause.clear(); self.pausebtn.setText('Pause'); state='Completed' if k=='done' else 'Cancelled' if self.cancel.is_set() else 'Failed'; self.taskbar_failed=state=='Failed'; self.status.setText(state if k=='done' or state=='Cancelled' else 'Failed · '+e[1]); self.eta.setText('Remaining: —'); self.progress.setRange(0,1000)
                if k=='done':self.progress.setValue(1000); self.percent.setText('100%')
                self.records.insert(0,dict(file=os.path.basename(self.dest),path=self.dest,status=state,date=time.strftime('%Y-%m-%d %H:%M'),bytes=self.received)); self.save('history.json',self.records); self.fill_history(); self.live({}); self.update_controls()
                if self.closing:self.close()
    def live(self,rates):
        total=sum(rates.values()); count=sum(self.counts.values()); self.speed.setText(f'{total/8:.2f} MB/s'); self.rate.setText(f'{total:.1f} Mbps · {sum(v>=.4 for v in rates.values())} transferring · Average {count/1e6/max(0.1,(self.paused_at or time.monotonic())-self.started-self.paused_total):.2f} MB/s' if self.busy else f'{total:.1f} Mbps · Combined live transfer'); base=max((self.bench.get(ip,0) for ip in self.counts),default=0); self.improve.setText(f'{(total/base-1)*100:+.1f}% vs fastest tested network' if base and total else 'Test networks to compare speeds' if not base else 'Waiting for transfer data')
        for n,b,s,l in self.rows:
            ip=n['ip']; v=self.counts.get(ip,0); l.setText(f'{rates.get(ip,0)/8:.2f} MB/s'); l.stats.setText(f'Downloaded: {v/1e6:.1f} MB · Share: {100*v/max(1,count):.0f}%'); l.health.setText('Not selected' if ip not in self.counts else 'Paused' if self.busy and self.pause.is_set() else 'Idle' if not self.busy else 'Transferring' if rates.get(ip,0)>=.4 else 'Low throughput / waiting')
        self.graph.values=(self.graph.values+[total])[-60:]; self.graph.update(); self.update_details()
    def sample(self):
        if not self.busy:return
        now=time.monotonic()
        if self.pause.is_set():
            self.speed_meter.reset(now,self.counts)
            rates={ip:0.0 for ip in self.counts}
        else:
            rates=self.speed_meter.update(now,self.counts)
        self.live(rates)
        rate=sum(rates.values())*1e6/8
        self.elapsed.setText('Elapsed: '+duration((self.paused_at or now)-self.started-self.paused_total))
        if self.pause.is_set():eta='Paused'
        elif self.total is None:eta='Unknown size' if self.received else 'Calculating'
        elif self.received>=self.total:eta='Finalizing'
        elif rate<=0:eta='Waiting'
        else:eta=duration((self.total-self.received)/rate)
        self.eta.setText('Remaining: '+eta)
    def sync_taskbar(self):
        if sys.platform=='darwin':
            app=QApplication.instance()
            if hasattr(app,'setBadgeNumber'):
                app.setBadgeNumber(max(1,min(100,int(100*self.received/self.total))) if self.busy and self.total else 0)
            return
        if sys.platform!='win32' or not self.isVisible():return
        value=round(min(1,max(0,self.received/max(1,self.total)))*1000) if self.total is not None else 0
        state=(8 if self.pause.is_set() else 1 if self.total is None else 2) if self.busy else 4 if self.taskbar_failed else 0
        self.taskbar.update(int(self.winId()),state,value if state in (2,4,8) else 0)
    def closeEvent(self,e):
        if self.busy:
            e.ignore()
            if QMessageBox.question(self,'OmniLnk','Cancel active download and close?')==QMessageBox.StandardButton.Yes:self.closing=True; self.cancel_download()
        else:
            self.taskbar.update(int(self.winId()),0); self.taskbar.close(); e.accept()

if __name__=='__main__':
    if sys.platform=='win32':
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('OmniLnk.Desktop')
        except (AttributeError,OSError): pass
    app=QApplication(sys.argv); app.setApplicationName('OmniLnk'); app.setWindowIcon(QIcon(str(ASSETS/'omnilnk.ico'))); app.setStyle('Fusion'); window=OmniLnk(); window.setWindowIcon(app.windowIcon()); window.show(); sys.exit(app.exec())
