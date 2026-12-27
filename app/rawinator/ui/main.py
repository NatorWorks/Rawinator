# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
import os,sys,json,time,shutil,tempfile,glob,getpass
import numpy as np
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from .. import APP,ID,VERSION
from . import i18n
from .i18n import tr
from .widgets import *
from ..core import rawio,pipeline
from ..core.engine import DATA
CONF=os.path.join((os.environ.get('APPDATA') if sys.platform=='win32' else os.environ.get('XDG_CONFIG_HOME')) or os.path.expanduser('~/.config'),'rawinator')
class Worker(QObject):
    """one processing child process; restarts itself after a crash"""
    event=Signal(dict); died=Signal()
    def __init__(s,parent):
        super().__init__(parent); s.p=None; s.buf=b''; s.quit=False
    def start(s):
        s.p=QProcess(s); s.p.setProcessChannelMode(QProcess.SeparateChannels); s.p.readyReadStandardOutput.connect(s.read); s.p.readyReadStandardError.connect(lambda:s.p.readAllStandardError()); s.p.finished.connect(s.fin); s.buf=b''; s.p.start(sys.executable,['-I','-m','rawinator','--worker'])
    def send(s,**k):
        if s.p is None or s.p.state()==QProcess.NotRunning: s.start()
        s.p.write((json.dumps(k)+'\n').encode())
    def read(s):
        s.buf+=bytes(s.p.readAllStandardOutput()); *l,s.buf=s.buf.split(b'\n')
        for x in l:
            try: s.event.emit(json.loads(x))
            except ValueError: pass
    def fin(s,*a):
        if not s.quit: s.p=None; s.died.emit()
    def stop(s):
        s.quit=True
        if s.p and s.p.state()!=QProcess.NotRunning: s.p.kill(); s.p.waitForFinished(1500)
class Thumbs(QThread):
    got=Signal(str,QImage,dict)
    def __init__(s,parent): super().__init__(parent); s.q=[]; s.m=QMutex(); s.c=QWaitCondition(); s.end=False
    def add(s,p,big=False):
        s.m.lock(); s.q.insert(0,(p,big)) if big else s.q.append((p,big)); s.c.wakeAll(); s.m.unlock()
        if not s.isRunning(): s.start(QThread.LowPriority)
    def run(s):
        while True:
            s.m.lock()
            while not s.q and not s.end: s.c.wait(s.m)
            if s.end: s.m.unlock(); return
            p,big=s.q.pop(0); s.m.unlock(); im=rawio.preview(p,2400 if big else 260); inf=rawio.info(rawio.exif(p)); q=QImage()
            if im is not None: q=QImage(im.data,im.shape[1],im.shape[0],im.shape[1]*3,QImage.Format_RGB888).copy()
            inf['big']=big; s.got.emit(p,q,inf)
    def stop(s): s.m.lock(); s.end=True; s.c.wakeAll(); s.m.unlock(); s.wait(4000)
EDITORS=[('darktable','darktable'),('rawtherapee','RawTherapee'),('ART','ART'),('digikam','digiKam'),('gimp','GIMP'),('krita','Krita'),('illuminator','Illuminator'),('alignator','Alignator')]
def find_editor(ex):
    """Pfad des Programms oder None. Unter Windows stehen Fotoprogramme nicht im Suchpfad, daher auch in den Programmordnern suchen."""
    f=shutil.which(ex)
    if f or sys.platform!='win32': return f and (f if sys.platform=='win32' else ex)
    import glob
    for r in(os.environ.get('ProgramFiles'),os.path.join(os.environ.get('LOCALAPPDATA') or '','Programs')):
        for m in('%s*/bin/%s.exe','%s*/%s.exe','%s*/*/%s.exe'):
            l=glob.glob(os.path.join(r or '',m%(ex,ex)))
            if l: return sorted(l)[-1]
def load(f,d):
    try: return json.load(open(os.path.join(CONF,f)))
    except Exception: return d
def save(f,d):
    os.makedirs(CONF,exist_ok=True); t=os.path.join(CONF,f+'.part'); json.dump(d,open(t,'w'),ensure_ascii=False,indent=1); os.replace(t,os.path.join(CONF,f))
class Main(QMainWindow):
    def __init__(s,files):
        super().__init__(); c=load('settings.json',{}); s.o=dict(pipeline.DEFAULT); s.o.update({k:v for k,v in c.get('o',{}).items() if k in s.o and type(v)==type(s.o[k])}); s.o['lens']=''
        s.o['sharp']=min(3,max(0,s.o['sharp'])); i18n.LANG=c.get('lang') or ('de' if QLocale.system().name().startswith('de') else 'en'); s.presets=load('presets.json',{}); s.gpu=None; s.infos={}; s.lensof={}; s.jobs={}; s.jid=0; s.queue=[]; s.cur=None; s.done=[]; s.fail=[]; s.shm=tempfile.mkdtemp(prefix='rawinator-',dir='/dev/shm' if os.access('/dev/shm',os.W_OK) else None)
        s.pv=Worker(s); s.pv.event.connect(s.onPreview); s.pv.died.connect(s.previewDied); s.bw=Worker(s); s.bw.event.connect(s.onBatch); s.bw.died.connect(s.batchDied); s.th=Thumbs(s); s.th.got.connect(s.onThumb); s.setWindowTitle(APP); s.resize(1280,820); s.setMinimumSize(940,600)
        s.model=QStandardItemModel(s); s.build(); g=c.get('geo')
        if g: s.restoreGeometry(QByteArray.fromBase64(g.encode()))
        s.gp=QProcess(s); s.gp.finished.connect(s.onGpu); s.gp.start(sys.executable,['-I','-m','rawinator','--probe-gpu']); s.ct=QTimer(s,interval=3500); s.ct.timeout.connect(s.cards); s.ct.start(); s.cards(); s.add(files)
    # ---------- layout
    def build(s):
        w=QWidget(); s.setCentralWidget(w); v=QVBoxLayout(w); v.setContentsMargins(0,0,0,0); v.setSpacing(0)
        top=QFrame(objectName='top'); v.addWidget(top); h=QHBoxLayout(top); h.setContentsMargins(14,9,12,9); h.setSpacing(8)
        lg=QLabel(); lg.setPixmap(QIcon(os.path.join(DATA,'rawinator.svg')).pixmap(QSize(28,28),s.devicePixelRatioF())); h.addWidget(lg); n=QLabel(APP); n.setStyleSheet('font-size:17px;font-weight:600'); h.addWidget(n); h.addSpacing(14)
        def tb(ic,t,f):
            b=QToolButton(); b.setIcon(icon(ic)); b.setIconSize(QSize(20,20)); b.setText(t); b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); b.clicked.connect(lambda *_:f()); h.addWidget(b); return b
        b=tb('photos',tr('Bilder'),s.pickFiles); b.setShortcut('Ctrl+O'); tb('folder',tr('Ordner'),s.pickFolder); s.cardB=tb('card',tr('Speicherkarte'),s.fromCard); s.cardB.hide(); h.addStretch()
        s.fitB=tb('fit',tr('Ganzes Bild'),lambda:s.view.fit()); s.meta=QLabel(); s.meta.setProperty('dim','1'); h.insertWidget(h.count()-1,s.meta)
        l=QComboBox(); l.addItems(['Deutsch','English']); l.setCurrentIndex(i18n.LANG=='en'); l.setToolTip(tr('Sprache')); l.activated.connect(s.setLang); h.addWidget(l); i=tb('info','',s.about); i.setToolButtonStyle(Qt.ToolButtonIconOnly); i.setToolTip(tr('Über Rawinator')); i.setAccessibleName(tr('Über Rawinator'))
        m=QHBoxLayout(); m.setSpacing(0); v.addLayout(m,1); L=QVBoxLayout(); L.setSpacing(0); m.addLayout(L,1); s.view=Viewer(); s.view.want.connect(s.askRegion); s.view.files.connect(s.add); L.addWidget(s.view,1)
        s.film=QListView(objectName='film'); s.film.setModel(s.model); s.film.setItemDelegate(FilmDelegate(s.film)); s.film.setFlow(QListView.LeftToRight); s.film.setWrapping(False); s.film.setFixedHeight(130); s.film.setSelectionMode(QAbstractItemView.ExtendedSelection); s.film.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel); s.film.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff); s.film.setEditTriggers(QAbstractItemView.NoEditTriggers); s.film.setContextMenuPolicy(Qt.CustomContextMenu); s.film.customContextMenuRequested.connect(s.menu); L.addWidget(s.film); s.film.selectionModel().selectionChanged.connect(s.selected); s.film.selectionModel().currentChanged.connect(s.current)
        QShortcut(QKeySequence.Delete,s.film,s.removeSel,context=Qt.WidgetShortcut)
        s.bar=QFrame(objectName='bottom'); L.addWidget(s.bar); bl=QHBoxLayout(s.bar); bl.setContentsMargins(14,8,12,8); s.stat=QLabel(); bl.addWidget(s.stat); s.prog=QProgressBar(); s.prog.setTextVisible(False); s.prog.setRange(0,1000); bl.addWidget(s.prog,100); s.eta=QLabel(); s.eta.setProperty('dim','1'); bl.addWidget(s.eta); s.stop=QPushButton(tr('Abbrechen')); s.stop.clicked.connect(s.cancel); bl.addWidget(s.stop); bl.addStretch(); s.of=QPushButton(tr('Ordner öffnen')); s.of.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(s.done[-1])))); bl.addWidget(s.of)
        s.ow=QPushButton(tr('Öffnen mit')); mm=QMenu(s.ow); s.ow.setMenu(mm); bl.addWidget(s.ow)
        for ex,nm in EDITORS:
            ex=find_editor(ex)
            if ex: mm.addAction(nm,lambda ex=ex:s.launch(ex))
        s.hasEd=bool(mm.actions()); s.film.setVisible(s.model.rowCount()>0); s.barMode('none' if not s.cur else 'run'); m.addWidget(s.panel()); s.updateBtn(); s.fitB.setEnabled(s.model.rowCount()>0)
    def panel(s):
        f=QFrame(objectName='panel'); f.setFixedWidth(322); v=QVBoxLayout(f); v.setContentsMargins(0,0,0,14); a=QScrollArea(); a.setWidgetResizable(True); a.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); v.addWidget(a,1); w=QWidget(); a.setWidget(w); l=QVBoxLayout(w); l.setContentsMargins(18,14,18,10); l.setSpacing(7)
        def head(t): 
            if l.count(): l.addSpacing(12); q=QFrame(); q.setFixedHeight(1); q.setStyleSheet('background:'+LINE); l.addWidget(q); l.addSpacing(6)
            x=QLabel(t); x.setProperty('h','1'); l.addWidget(x)
        def row(t,x): h=QHBoxLayout(); q=QLabel(t); q.setProperty('dim','1'); q.setFixedWidth(104); h.addWidget(q); h.addWidget(x,1); l.addLayout(h); return x
        def combo(vals,cur,fn): 
            c=QComboBox(); c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); c.setMinimumContentsLength(6); c.wheelEvent=lambda e:e.ignore(); [c.addItem(n,k) for k,n in vals]; c.setCurrentIndex(max(0,c.findData(cur))); c.activated.connect(lambda i:fn(c.itemData(i))); return c
        s.prs=combo([('',tr('Standard'))]+[(k,k) for k in s.presets],s.o.get('preset',''),s.usePreset); h=QHBoxLayout(); q=QLabel(tr('Voreinstellung')); q.setProperty('dim','1'); h.addWidget(q); h.addWidget(s.prs,1); b=QToolButton(); b.setText('…'); b.setToolTip(tr('Speichern …')); b.setAccessibleName(tr('Speichern …')); mm=QMenu(b); mm.addAction(tr('Speichern …'),s.savePreset); mm.addAction(tr('Löschen'),s.delPreset); b.setMenu(mm); b.setPopupMode(QToolButton.InstantPopup); b.setStyleSheet('QToolButton::menu-indicator{image:none}'); h.addWidget(b); l.addLayout(h)
        head(tr('KI-Entrauschung')); x=Slide(tr('Luminanz'),tr('100 = Rauschen vollständig entfernen. Kleinere Werte lassen feines Korn stehen.'),s.o['luma'],100); x.changed.connect(lambda v:s.set('luma',v)); l.addWidget(x); x=Slide(tr('Details'),tr('Hebt feine Strukturen nach dem Entrauschen an.'),s.o['detail'],0); x.changed.connect(lambda v:s.set('detail',v)); l.addWidget(x)
        s.dev=combo([],'',lambda v:s.set('device',v)); row(tr('Rechnen mit'),s.dev); s.fillDev()
        head(tr('Optik')); s.lensL=QPushButton(); s.lensL.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed); s.lensL.setProperty('flat','1'); s.lensL.setStyleSheet('text-align:left;padding:4px 6px;margin-left:-6px;color:'+DIM); s.lensL.clicked.connect(s.pickLens); s.lensL.setToolTip(tr('Objektiv wählen')); l.addWidget(s.lensL); s.showLens()
        def sw(t,k,tip=''): 
            x=Switch(t); x.setChecked(s.o[k]); x.toggled.connect(lambda v:s.set(k,v)); x.setToolTip(tip); l.addWidget(x); return x
        sw(tr('Verzeichnung'),'dist'); sw(tr('Farbsäume'),'tca'); sw(tr('Vignettierung'),'vig'); q=QLabel(tr('Objektivschärfe')); l.addWidget(q); x=Seg([tr('Aus'),tr('Sanft'),tr('Normal'),tr('Stark')],s.o['sharp']); x.changed.connect(lambda v:s.set('sharp',v)); l.addWidget(x)
        head(tr('Ausgabe')); h=QHBoxLayout(); h.setSpacing(0); l.addLayout(h)
        for t,k in(('DNG','dng'),('TIFF 16 Bit','tiff'),('JPEG','jpg')): b=QPushButton(t); b.setProperty('seg','1'); b.setCheckable(True); b.setChecked(s.o[k]); b.setMinimumWidth(60); b.toggled.connect(lambda v,k=k:(s.set(k,v),s.updateBtn())); h.addWidget(b,1)
        sw(tr('DNG verlustfrei komprimieren'),'compress'); row(tr('Farbraum'),combo([(k,k) for k in('sRGB','Adobe RGB','ProPhoto RGB')],s.o['space'],lambda v:s.set('space',v))); sp=QSpinBox(); sp.wheelEvent=lambda e:e.ignore(); sp.setRange(50,100); sp.setValue(s.o['quality']); sp.valueChanged.connect(lambda v:s.set('quality',v)); row(tr('JPEG-Qualität'),sp)
        s.dst=row(tr('Speichern in'),combo([('sub',tr('Unterordner')),('same',tr('Neben dem Original')),('folder',tr('Fester Ordner'))],s.o['dest'],s.setDest)); s.dl=QLineEdit(); s.dl.editingFinished.connect(s.destEdited); l.addWidget(s.dl); s.showDest(); e=QLineEdit(s.o['name']); e.setToolTip(tr('Platzhalter: {name} {date} {time} {camera} {lens} {iso} {nr} {app}')); e.textChanged.connect(lambda t:s.set('name',t)); row(tr('Dateiname'),e); row(tr('Falls vorhanden'),combo([('number',tr('Nummer anhängen')),('overwrite',tr('Überschreiben')),('skip',tr('Überspringen'))],s.o['exists'],lambda v:s.set('exists',v))); l.addStretch()
        h=QHBoxLayout(); h.setContentsMargins(18,4,18,0); v.addLayout(h); s.go=QPushButton(); s.go.setProperty('main','1'); s.go.clicked.connect(s.process); h.addWidget(s.go); return f
    def rebuild(s):
        paths=s.sel(); s.view.clear(); s.build(); s.cards(); m=s.film.selectionModel()
        for i in range(s.model.rowCount()):
            if s.model.item(i).data(Qt.UserRole) in paths: m.select(s.model.index(i,0),QItemSelectionModel.Select)
        if paths: s.film.setCurrentIndex(next(s.model.index(i,0) for i in range(s.model.rowCount()) if s.model.item(i).data(Qt.UserRole)==paths[0])); s.showPath(paths[0])
    def setLang(s,i): i18n.LANG='en' if i else 'de'; s.store(); QTimer.singleShot(0,s.rebuild)
    def set(s,k,v):
        s.o[k]=v
        if k in('luma','detail','sharp','device'): s.view.refresh()
    # ---------- presets, lens, destination
    def usePreset(s,k): p=s.presets.get(k) if k else {q:pipeline.DEFAULT[q] for q in pipeline.DEFAULT if q not in('device',)}; s.o.update({a:b for a,b in (p or {}).items() if a in pipeline.DEFAULT}); s.o['preset']=k; QTimer.singleShot(0,s.rebuild)
    def savePreset(s):
        n,ok=QInputDialog.getText(s,tr('Voreinstellung'),tr('Name der Voreinstellung'))
        if ok and n.strip(): s.presets[n.strip()]={k:v for k,v in s.o.items() if k not in('device','lens','preset')}; s.o['preset']=n.strip(); save('presets.json',s.presets); QTimer.singleShot(0,s.rebuild)
    def delPreset(s):
        k=s.prs.currentData()
        if k: s.presets.pop(k,None); s.o['preset']=''; save('presets.json',s.presets); QTimer.singleShot(0,s.rebuild)
    def curPath(s): i=s.film.currentIndex(); return i.data(Qt.UserRole) if i.isValid() else None
    def showLens(s):
        p=s.curPath() if hasattr(s,'film') else None; inf=s.infos.get(p)
        if not inf: s.lensL.setText(tr('Objektiv')+': '+tr('Automatisch')); s.lensL.setEnabled(False); return
        from ..core import lens
        n=s.lensof.get(p)
        if not n:
            try: l=lens.find(inf)[1]; n=l and lens.label(l)
            except Exception: n=None
        t=n or (inf['lens']+' – '+tr('kein Profil gefunden') if inf['lens'] else tr('Kein Objektiv erkannt')); s.lensL.setEnabled(True); s.lensL.setText(s.lensL.fontMetrics().elidedText(t,Qt.ElideRight,262)); s.lensL.setToolTip(t+'\n'+tr('Objektiv wählen'))
    def pickLens(s):
        p=s.curPath(); inf=s.infos.get(p)
        if not inf: return
        from ..core import lens
        d=QDialog(s); d.setWindowTitle(tr('Objektiv wählen')); d.resize(520,520); l=QVBoxLayout(d); e=QLineEdit(placeholderText=tr('Suchen')); l.addWidget(e); w=QListWidget(objectName='pick'); l.addWidget(w,1); names=[lens.label(a) for a in lens.candidates(lens.camera(inf))]
        def fill(t=''): w.clear(); w.addItem(tr('Automatisch')); w.addItems([n for n in names if all(k in n.lower() for k in t.lower().split())])
        fill(); e.textChanged.connect(fill); b=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); b.button(QDialogButtonBox.Cancel).setText(tr('Abbrechen')); b.accepted.connect(d.accept); b.rejected.connect(d.reject); w.itemDoubleClicked.connect(lambda *_:d.accept()); l.addWidget(b)
        if d.exec() and w.currentItem():
            n=w.currentItem().text(); auto=w.currentRow()==0
            for q in s.sel() or [p]:
                if auto: s.lensof.pop(q,None)
                elif s.infos.get(q,{}).get('model')==inf['model']: s.lensof[q]=n
            s.showLens()
    def setDest(s,v):
        s.o['dest']=v
        if v=='folder':
            f=QFileDialog.getExistingDirectory(s,tr('Ordner auswählen'),s.o['folder'] or os.path.expanduser('~'))
            if f: s.o['folder']=f
            elif not s.o['folder']: s.o['dest']='sub'; s.dst.setCurrentIndex(0)
        s.showDest()
    def showDest(s): s.dl.setVisible(s.o['dest']!='same'); s.dl.setReadOnly(s.o['dest']=='folder'); s.dl.setText(s.o['sub'] if s.o['dest']=='sub' else s.o['folder'])
    def destEdited(s):
        if s.o['dest']=='sub': s.o['sub']=s.dl.text().strip() or 'Rawinator'
    # ---------- gpu
    def fillDev(s):
        s.dev.clear()
        if s.gpu is None: s.dev.addItem(tr('Grafikkarte wird geprüft …'),'auto'); s.dev.setEnabled(False); return
        s.dev.setEnabled(True)
        for d in s.gpu: s.dev.addItem(d['name'],d['name'])
        s.dev.addItem(tr('Prozessor'),'cpu'); i=s.dev.findData(s.o['device']); s.dev.setCurrentIndex(max(0,i)); s.dev.setToolTip(s.dev.currentText())
    def onGpu(s,*a):
        g=[]
        for l in bytes(s.gp.readAllStandardOutput()).decode(errors='replace').splitlines():
            if l.startswith('PROBE'):
                d=json.loads(l[6:])
                if d['ok']: g.append(d)
        s.gpu=sorted(g,key=lambda d:({0:0,1:1,2:2}.get(d['type'],3),d['id'])); s.fillDev(); s.updateBtn()
        if s.view.zoom: s.view.refresh()
    def devId(s):
        k=s.o['device']
        if k=='cpu' or not s.gpu: return -1
        return next((d['id'] for d in s.gpu if d['name']==k),s.gpu[0]['id'])
    # ---------- files
    def pickFiles(s): e=' '.join('*%s *%s'%(x,x.upper()) for x in sorted(rawio.EXT)); f,_=QFileDialog.getOpenFileNames(s,tr('RAW-Dateien auswählen'),load('last.json',{}).get('d',''),'RAW (%s)'%e); s.add(f)
    def pickFolder(s):
        f=QFileDialog.getExistingDirectory(s,tr('Ordner auswählen'),load('last.json',{}).get('d',''))
        if f: s.add([f])
    def mounts(s):
        u=getpass.getuser(); o=[]
        for b in('/media/'+u,'/run/media/'+u):
            try: o+=[os.path.join(b,d,'DCIM') for d in os.listdir(b) if os.path.isdir(os.path.join(b,d,'DCIM'))]
            except OSError: pass
        return o
    def cards(s): s.cardB.setVisible(bool(s.mounts()))
    def fromCard(s): s.add(s.mounts())
    def add(s,fs):
        have={s.model.item(i).data(Qt.UserRole) for i in range(s.model.rowCount())}; new=[]
        for f in fs or []:
            f=os.path.abspath(f)
            if os.path.isdir(f):
                for r,ds,q in os.walk(f): ds.sort(); new+=[os.path.join(r,x) for x in sorted(q) if rawio.is_raw(x) and not x.startswith('.')]
            elif rawio.is_raw(f) and os.path.isfile(f): new.append(f)
        new=[f for f in dict.fromkeys(new) if f not in have]
        if fs and not new:
            if not have: QMessageBox.information(s,APP,tr('Keine RAW-Dateien gefunden.'))
            return
        for f in new: i=QStandardItem(os.path.basename(f)); i.setData(f,Qt.UserRole); i.setToolTip(f); s.model.appendRow(i); s.th.add(f)
        if new:
            save('last.json',{'d':os.path.dirname(new[0])}); s.film.show(); s.film.selectAll()
            if not have: s.film.selectionModel().setCurrentIndex(s.model.index(0,0),QItemSelectionModel.NoUpdate)
        s.updateBtn()
    def item(s,p): return next((s.model.item(i) for i in range(s.model.rowCount()) if s.model.item(i).data(Qt.UserRole)==p),None)
    def onThumb(s,p,im,inf):
        big=inf.pop('big'); s.infos[p]=inf; it=s.item(p)
        if big:
            if p==s.curPath() and not im.isNull(): s.view.setPreview(QPixmap.fromImage(im))
        elif it: it.setData(QPixmap.fromImage(im) if not im.isNull() else None,Qt.UserRole+1)
        if p==s.curPath(): s.showMeta(p); s.showLens()
    def showMeta(s,p):
        i=s.infos.get(p)
        s.meta.setText('' if not i else '   ·   '.join(x for x in(i['model'],'ISO %s'%i['iso'] if i['iso'] else '','%g mm'%i['focal'] if i['focal'] else '','f/%g'%i['fnum'] if i['fnum'] else '') if x))
    def current(s,a,b):
        if a.isValid(): s.showPath(a.data(Qt.UserRole))
    def showPath(s,p):
        s.view.clear(); it=s.item(p); t=it and it.data(Qt.UserRole+1)
        if t: s.view.setPreview(t)
        s.th.add(p,True); s.showMeta(p); s.showLens(); s.fitB.setEnabled(True)
    def sel(s): return [i.data(Qt.UserRole) for i in sorted(s.film.selectionModel().selectedIndexes(),key=lambda i:i.row())]
    def selected(s,*a): s.updateBtn()
    def updateBtn(s):
        n=len(s.sel()); s.go.setText(tr('Bild verarbeiten') if n<=1 else tr('{n} Bilder verarbeiten',n=n)); s.go.setEnabled(n>0 and not s.cur and s.gpu is not None and any(s.o[k] for k in('dng','tiff','jpg'))); s.go.setToolTip('' if any(s.o[k] for k in('dng','tiff','jpg')) else tr('Bitte mindestens ein Ausgabeformat wählen.'))
    def menu(s,pt):
        m=QMenu(s); m.addAction(tr('Alle auswählen'),s.film.selectAll); m.addAction(tr('Entfernen'),s.removeSel); m.addAction(tr('Alle entfernen'),lambda:(s.film.selectAll(),s.removeSel())); m.exec(s.film.mapToGlobal(pt))
    def removeSel(s):
        busy={j[0] for j in s.queue}|({s.cur[0]} if s.cur else set()); ps=[p for p in s.sel() if p not in busy]; s.film.setUpdatesEnabled(False)
        for i in range(s.model.rowCount()-1,-1,-1):
            if s.model.item(i).data(Qt.UserRole) in ps: s.model.removeRow(i)
        s.film.setUpdatesEnabled(True)
        if not s.model.rowCount(): s.view.clear(); s.film.hide(); s.meta.setText(''); s.fitB.setEnabled(False); s.showLens()
        s.updateBtn()
    # ---------- preview
    def askRegion(s,x,y,w,h):
        p=s.curPath()
        if not p: return
        s.jid+=1; s.pid=s.jid; s.pargs=(x,y,w,h); s.pv.send(cmd='region',id=s.jid,path=p,x=x,y=y,w=w,h=h,dev=s.devId(),o=s.o,out=os.path.join(s.shm,'p%d.npy'%(s.jid%4)))
    def onPreview(s,e):
        if e['id']!=getattr(s,'pid',0): return
        if e['ev']=='region' and s.view.zoom:
            z=np.load(e['file']); q=[QPixmap.fromImage(QImage(a.tobytes(),a.shape[1],a.shape[0],a.shape[1]*3,QImage.Format_RGB888).copy()) for a in z]; s.view.result(q[0],q[1],*[e[k] for k in 'xywhWH'])
        elif e['ev']=='error': s.view.busy=False; s.view.msg=tr('Zu wenig Arbeitsspeicher') if e['msg']=='memory' else tr('Nicht lesbar')+': '+e['msg']; s.view.update()
    def gpuLost(s): 
        if s.o['device']!='cpu' and s.gpu: s.o['device']='cpu'; s.fillDev(); s.stat.setText(tr('Die Grafikkarte hat nicht geantwortet. Es wird mit dem Prozessor weitergerechnet.')); return True
        return False
    def previewDied(s):
        if s.gpuLost(): s.view.refresh()
        else: s.view.busy=False; s.view.msg=tr('Nicht lesbar'); s.view.update()
    # ---------- batch
    def process(s):
        ps=s.sel()
        if not ps or s.cur: return
        s.store(); s.done=[]; s.fail=[]; s.skip=0; s.queue=[(p,i+1) for i,p in enumerate(ps)]; s.total=len(ps); s.t0=time.time(); s.stopped=False
        for p in ps: s.item(p).setData(None,Qt.UserRole+2)
        s.next()
    def next(s):
        if not s.queue or s.stopped: return s.finished()
        s.cur=s.queue.pop(0); s.sendCur(); s.barMode('run'); s.updateBtn()
    def sendCur(s):
        p,n=s.cur; s.jid+=1; s.bid=s.jid; o=dict(s.o,dev=s.devId(),lens=s.lensof.get(p,'')); s.item(p).setData('run',Qt.UserRole+2); s.bw.send(cmd='run',id=s.bid,path=p,o=o,n=n); s.stat.setText(tr('Bild {i} von {n}',i=s.total-len(s.queue),n=s.total)+'  ·  '+os.path.basename(p)); s.step(0)
    def step(s,f):
        k=(s.total-len(s.queue)-1+f)/s.total; s.prog.setValue(int(k*1000)); t=time.time()-s.t0
        if k>.03 and t>4: r=t*(1-k)/k; s.eta.setText(tr('noch etwa {t}',t='%d s'%(int(r/5)*5+5) if r<90 else '%d min'%round(r/60)))
        else: s.eta.setText('')
    def onBatch(s,e):
        if not s.cur or e['id']!=s.bid: return
        ev=e['ev']; it=s.item(s.cur[0])
        if ev=='progress': return s.step(e['f'])
        if ev=='done': s.done+=e['files']; s.skip+=bool(e['rep'].get('skipped')); it and it.setData('ok',Qt.UserRole+2)
        elif ev=='cancelled': it and it.setData(None,Qt.UserRole+2)
        else: m=tr('Zu wenig Arbeitsspeicher') if e['msg']=='memory' else e['msg']; s.fail.append((s.cur[0],m)); it and (it.setData('err',Qt.UserRole+2),it.setToolTip(s.cur[0]+'\n'+m))
        s.next()
    def batchDied(s):
        if not s.cur: return
        if s.gpuLost(): s.sendCur()
        else: s.onBatch(dict(id=s.bid,ev='error',msg=tr('Nicht lesbar')))
    def cancel(s): s.stopped=True; s.stop.setEnabled(False); s.bw.send(cmd='cancel',id=s.bid)
    def finished(s):
        s.cur=None; s.queue=[]; n=s.total-len(s.fail)-s.skip; s.updateBtn(); t=tr('Abgebrochen') if s.stopped else tr('Fertig: 1 Bild') if n==1 else tr('Fertig: {n} Bilder',n=n)
        if s.skip: t+='  ·  %d '%s.skip+tr('bereits vorhanden')
        if s.fail: t+='  ·  '+tr('{n} fehlgeschlagen',n=len(s.fail)); s.stat.setToolTip('\n'.join(os.path.basename(p)+': '+m for p,m in s.fail))
        else: s.stat.setToolTip('')
        s.stat.setText(t); s.barMode('done')
        if not s.isActiveWindow(): QApplication.alert(s)
    def barMode(s,m):
        s.bar.setVisible(m!='none'); r=m=='run'; s.prog.setVisible(r); s.eta.setVisible(r); s.stop.setVisible(r); s.stop.setEnabled(True); s.of.setVisible(m=='done' and bool(s.done)); s.ow.setVisible(m=='done' and bool(s.done) and s.hasEd)
    def launch(s,ex): f=[p for p in s.done if p.endswith('.dng')] or s.done; QProcess.startDetached(ex,f)
    # ---------- misc
    def about(s):
        d=QDialog(s); d.setWindowTitle(tr('Über Rawinator')); l=QVBoxLayout(d); l.setContentsMargins(34,28,34,22); l.setSpacing(8); i=QLabel(); i.setPixmap(QIcon(os.path.join(DATA,'rawinator.svg')).pixmap(QSize(92,92),s.devicePixelRatioF())); i.setAlignment(Qt.AlignCenter); l.addWidget(i); t=QLabel('%s %s'%(APP,VERSION)); t.setAlignment(Qt.AlignCenter); t.setStyleSheet('font-size:22px;font-weight:600'); l.addWidget(t)
        for x in(tr('Ein Projekt von Sascha Pape'),'© 2026 Sascha Pape'): q=QLabel(x); q.setAlignment(Qt.AlignCenter); l.addWidget(q)
        q=QLabel(tr('Alle Fotos bleiben auf deinem Rechner. Originale werden nie verändert.')); q.setProperty('dim','1'); q.setWordWrap(True); q.setAlignment(Qt.AlignCenter); l.addWidget(q); e=QPlainTextEdit(open(os.path.join(DATA,'CREDITS.txt'),encoding='utf-8').read()); e.setReadOnly(True); e.setMinimumSize(520,210); e.setStyleSheet('background:#17191c;border:1px solid '+LINE); l.addWidget(e); b=QPushButton(tr('Schließen')); b.clicked.connect(d.accept); l.addWidget(b,0,Qt.AlignCenter); d.exec()
    def store(s): save('settings.json',dict(o=s.o,lang=i18n.LANG,geo=bytes(s.saveGeometry().toBase64()).decode()))
    def closeEvent(s,e):
        if s.cur:
            m=QMessageBox(QMessageBox.Question,APP,tr('Es wird noch gerechnet. Wirklich beenden?'),parent=s); q=m.addButton(tr('Beenden'),QMessageBox.DestructiveRole); k=m.addButton(tr('Weiterrechnen'),QMessageBox.RejectRole); m.setDefaultButton(k); m.exec()
            if m.clickedButton()!=q: return e.ignore()
        s.store(); s.pv.stop(); s.bw.stop(); s.th.stop()
        if s.gp.state()!=QProcess.NotRunning: s.gp.kill(); s.gp.waitForFinished(1000)
        shutil.rmtree(s.shm,ignore_errors=True); e.accept()
def run(a):
    QApplication.setApplicationName(APP); QApplication.setApplicationVersion(VERSION); QGuiApplication.setDesktopFileName(ID); q=QApplication([APP]); q.setStyle('Fusion'); p=QPalette()
    for r,c in((QPalette.Window,BG),(QPalette.WindowText,TXT),(QPalette.Base,'#17191c'),(QPalette.AlternateBase,PANEL),(QPalette.Text,TXT),(QPalette.Button,'#2c3036'),(QPalette.ButtonText,TXT),(QPalette.Highlight,'#8a5c17'),(QPalette.HighlightedText,'#ffffff'),(QPalette.ToolTipBase,'#0f1113'),(QPalette.ToolTipText,TXT),(QPalette.PlaceholderText,DIM)): p.setColor(r,QColor(c))
    q.setPalette(p); q.setStyleSheet(QSS); q.setWindowIcon(QIcon(os.path.join(DATA,'rawinator.svg'))); w=Main([x for x in a if not x.startswith('-')]); w.showMaximized()
    if os.environ.get('RAWINATOR_TEST'): exec(open(os.environ['RAWINATOR_TEST']).read(),dict(w=w,q=q))
    return q.exec()
