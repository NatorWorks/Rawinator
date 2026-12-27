# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from .i18n import tr
BG='#191b1e'; PANEL='#212428'; LINE='#33373d'; TXT='#e7e9ea'; DIM='#a1a8af'; ACC='#f0a63a'; ACC2='#ffbf63'
QSS=f'''
*{{font-size:13px;color:{TXT};}} QMainWindow,QDialog,QMessageBox{{background:{BG};}} QToolTip{{background:#0f1113;color:{TXT};border:1px solid {LINE};padding:5px;}}
#panel{{background:{PANEL};border-left:1px solid {LINE};}} #panel QScrollArea,#panel QScrollArea>QWidget>QWidget{{background:{PANEL};border:0;}} #top{{background:{PANEL};border-bottom:1px solid {LINE};}} #bottom{{background:{PANEL};border-top:1px solid {LINE};}}
QLabel{{background:transparent;}} QLabel[dim="1"]{{color:{DIM};}} QLabel[h="1"]{{font-size:14px;font-weight:600;}}
QPushButton,QToolButton{{background:#2c3036;border:1px solid #3b4047;border-radius:6px;padding:6px 12px;}} QPushButton:hover,QToolButton:hover{{background:#373c43;}} QPushButton:pressed,QToolButton:pressed{{background:#24272c;}} QPushButton:focus,QToolButton:focus,QComboBox:focus,QLineEdit:focus{{border-color:{ACC};}}
QPushButton:disabled{{color:#737a82;background:#25282c;}} QPushButton[main="1"]{{background:{ACC};color:#1c1407;border:0;font-size:15px;font-weight:600;padding:11px;}} QPushButton[main="1"]:hover{{background:{ACC2};}} QPushButton[main="1"]:disabled{{background:#3a3e44;color:#8a9198;}} QPushButton[main="1"]:focus{{border:2px solid #fff;}}
QPushButton[flat="1"],QToolButton[flat="1"]{{background:transparent;border:1px solid transparent;}} QPushButton[flat="1"]:hover,QToolButton[flat="1"]:hover{{background:#2f3339;}} QPushButton[flat="1"]:focus,QToolButton[flat="1"]:focus{{border-color:{ACC};}}
QPushButton[seg="1"]{{border-radius:0;padding:5px 0;background:#2a2d32;}} QPushButton[seg="1"]:checked{{background:{ACC};color:#1c1407;border-color:{ACC};font-weight:600;}}
QComboBox,QLineEdit,QSpinBox{{background:#17191c;border:1px solid #3b4047;border-radius:5px;padding:5px 8px;selection-background-color:{ACC};selection-color:#111;}} QComboBox::drop-down{{border:0;width:22px;}} QComboBox QAbstractItemView,QMenu,QListWidget#pick{{background:#23262a;border:1px solid {LINE};selection-background-color:#3d434b;outline:0;}} QMenu::item{{padding:6px 24px 6px 14px;}} QMenu::item:selected{{background:#3d434b;}}
QSlider::groove:horizontal{{height:4px;background:#3b4047;border-radius:2px;}} QSlider::sub-page:horizontal{{background:{ACC};border-radius:2px;}} QSlider::handle:horizontal{{width:16px;height:16px;margin:-6px 0;border-radius:8px;background:#f3f4f4;}} QSlider::handle:horizontal:hover,QSlider::handle:horizontal:focus{{background:{ACC2};}}
QProgressBar{{background:#17191c;border:0;border-radius:3px;height:6px;}} QProgressBar::chunk{{background:{ACC};border-radius:3px;}}
QScrollBar:vertical{{background:transparent;width:10px;}} QScrollBar:horizontal{{background:transparent;height:10px;}} QScrollBar::handle{{background:#464c54;border-radius:4px;min-width:30px;min-height:30px;margin:1px;}} QScrollBar::add-line,QScrollBar::sub-line{{width:0;height:0;}} QScrollBar::add-page,QScrollBar::sub-page{{background:transparent;}}
QListView#film{{background:{BG};border:0;border-top:1px solid {LINE};outline:0;}}
'''
_P={'photos':'M4 5h16v14H4z M4 16l5-5 4 4 2-2 5 5 M15.5 9.5a1.2 1.2 0 1 0 .01 0','folder':'M3 6h6l2 2h10v11H3z','card':'M6 3h9l4 4v14H6z M10 3v4 M13 3v4','info':'M12 3a9 9 0 1 0 .01 0 M12 11v6 M12 7.5v.2','fit':'M4 9V4h5 M20 9V4h-5 M4 15v5h5 M20 15v5h-5','split':'M4 5h16v14H4z M12 3v18','open':'M10 5H5v14h14v-5 M13 4h7v7 M20 4l-9 9'}
def icon(n,c=TXT,s=22):
    pm=QPixmap(s*2,s*2); pm.fill(Qt.transparent); p=QPainter(pm); p.setRenderHint(QPainter.Antialiasing); from PySide6.QtSvg import QSvgRenderer
    QSvgRenderer(QByteArray(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="{_P[n]}"/></svg>'.encode())).render(p); p.end(); pm.setDevicePixelRatio(2); return QIcon(pm)
class Switch(QAbstractButton):
    def __init__(s,text): super().__init__(); s.setText(text); s.setCheckable(True); s.setCursor(Qt.PointingHandCursor); s.setMinimumHeight(28); s.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
    def sizeHint(s): return QSize(s.fontMetrics().horizontalAdvance(s.text())+56,28)
    def paintEvent(s,e):
        p=QPainter(s); p.setRenderHint(QPainter.Antialiasing); h=s.height(); on=s.isChecked(); r=QRectF(s.width()-37,h/2-9,34,18)
        p.setPen(QColor(TXT)); p.drawText(QRect(0,0,s.width()-42,h),Qt.AlignVCenter|Qt.AlignLeft,s.text())
        p.setPen(QPen(QColor(ACC2),1.5) if s.hasFocus() else Qt.NoPen); p.setBrush(QColor(ACC if on else '#454b53')); p.drawRoundedRect(r,9,9); p.setPen(Qt.NoPen); p.setBrush(QColor('#fff')); p.drawEllipse(QPointF(r.right()-9 if on else r.left()+9,r.center().y()),6.5,6.5)
class Slide(QWidget):
    changed=Signal(int)
    def __init__(s,text,tip,v,reset):
        super().__init__(); l=QVBoxLayout(s); l.setContentsMargins(0,2,0,4); l.setSpacing(4); h=QHBoxLayout(); l.addLayout(h); a=QLabel(text); h.addWidget(a); h.addStretch(); s.v=QLabel(); s.v.setMinimumWidth(30); s.v.setAlignment(Qt.AlignRight); h.addWidget(s.v)
        s.s=QSlider(Qt.Horizontal); s.s.setRange(0,100); s.s.setAccessibleName(text); l.addWidget(s.s); s.setToolTip(tip); s.reset=reset; s.s.valueChanged.connect(lambda q:(s.v.setText(str(q)),s.changed.emit(q))); s.s.setValue(v); s.v.setText(str(v)); s.s.installEventFilter(s); a.installEventFilter(s)
    def eventFilter(s,o,e):
        if e.type()==QEvent.MouseButtonDblClick: s.s.setValue(s.reset); return True
        if e.type()==QEvent.Wheel: e.ignore(); return True
        return False
class Seg(QWidget):
    changed=Signal(int)
    def __init__(s,names,v):
        super().__init__(); l=QHBoxLayout(s); l.setContentsMargins(0,0,0,0); l.setSpacing(0); s.g=QButtonGroup(s)
        for i,n in enumerate(names):
            b=QPushButton(n); b.setCheckable(True); b.setProperty('seg','1'); b.setMinimumWidth(40); b.setChecked(i==v); s.g.addButton(b,i); l.addWidget(b,1)
        s.g.idClicked.connect(s.changed)
    def set(s,v): s.g.button(v).setChecked(True)
class Viewer(QWidget):
    """fit view of the camera preview, 100 % before/after view with a movable divider"""
    want=Signal(float,float,int,int); files=Signal(list)
    def __init__(s):
        super().__init__(); s.setAcceptDrops(True); s.setMouseTracking(True); s.setMinimumSize(420,300); s.setFocusPolicy(Qt.StrongFocus); s.t=QTimer(s,singleShot=True,interval=180); s.t.timeout.connect(s._ask); s.clear()
    def clear(s): s.pm=None; s.a=s.b=None; s.zoom=False; s.c=[.5,.5]; s.split=.5; s.busy=False; s.rect0=None; s.full=None; s.drag=None; s.msg=''; s.update()
    def setPreview(s,im): s.pm=im; s.update()
    def fitRect(s):
        if s.pm is None: return QRect()
        z=s.pm.size().scaled(s.size()-QSize(32,32),Qt.KeepAspectRatio); return QRect(QPoint((s.width()-z.width())//2,(s.height()-z.height())//2),z)
    def dpr(s): return s.devicePixelRatioF()
    def _ask(s):
        if s.zoom: s.busy=True; s.msg=''; s.update(); d=s.dpr(); s.want.emit(s.c[0],s.c[1],max(64,int(s.width()*d)),max(64,int(s.height()*d)))
    def refresh(s):
        if s.zoom: s.t.start()
    def result(s,a,b,x,y,w,h,W,H): s.a,s.b=a,b; s.rect0=(x,y,w,h); s.full=(W,H); s.c=[(x+w/2)/W,(y+h/2)/H]; s.off=QPointF(0,0); s.busy=False; s.update()
    off=QPointF(0,0)
    def fit(s): s.zoom=False; s.a=s.b=None; s.busy=False; s.setCursor(Qt.ArrowCursor); s.update()
    def origin(s):
        d=s.dpr(); w,h=s.rect0[2]/d,s.rect0[3]/d; return QPointF((s.width()-w)/2,(s.height()-h)/2)+s.off
    def paintEvent(s,e):
        p=QPainter(s); p.fillRect(s.rect(),QColor(BG)); p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        if s.pm is None:
            r=QRectF(s.rect()).adjusted(28,28,-28,-28); p.setPen(QPen(QColor('#444a52'),1.5,Qt.DashLine)); p.drawRoundedRect(r,12,12); f=p.font(); f.setPixelSize(21); f.setWeight(QFont.DemiBold); p.setFont(f); p.setPen(QColor(TXT)); c=r.center().y(); p.drawText(QRectF(r.left(),c-34,r.width(),30),Qt.AlignCenter,tr('RAW-Fotos hierher ziehen')); f.setPixelSize(14); f.setWeight(QFont.Normal); p.setFont(f); p.setPen(QColor(DIM)); p.drawText(QRectF(r.left(),c+4,r.width(),24),Qt.AlignCenter,tr('oder oben Bilder bzw. einen Ordner hinzufügen')); return
        if not s.zoom or s.a is None:
            r=s.fitRect()
            if s.zoom and s.a is None:
                d=s.dpr(); q=6000/max(s.pm.width(),s.pm.height())/d; w,h=s.pm.width()*q,s.pm.height()*q; p.drawPixmap(QRectF(s.width()/2-s.c[0]*w,s.height()/2-s.c[1]*h,w,h),s.pm,QRectF(s.pm.rect()))
            else: p.drawPixmap(r,s.pm); s.chip(p,tr('Ins Bild klicken: Vergleich bei 100 %'),s.width()/2,s.height()-34)
        else:
            o=s.origin(); d=s.dpr(); w,h=s.rect0[2]/d,s.rect0[3]/d; x=s.width()*s.split; T=QRectF(o.x(),o.y(),w,h); src=QRectF(s.a.rect())
            p.save(); p.setClipRect(QRectF(0,0,x,s.height())); p.drawPixmap(T,s.a,src); p.restore(); p.save(); p.setClipRect(QRectF(x,0,s.width()-x,s.height())); p.drawPixmap(T,s.b,src); p.restore()
            p.setPen(QPen(QColor(255,255,255,230),1.6)); p.drawLine(QPointF(x,0),QPointF(x,s.height())); y=s.height()/2; p.setBrush(QColor(BG)); p.drawEllipse(QPointF(x,y),15,15); p.setBrush(QColor('#fff')); p.setPen(Qt.NoPen)
            for k in(-1,1): p.drawPolygon(QPolygonF([QPointF(x+k*10,y),QPointF(x+k*4.5,y-5),QPointF(x+k*4.5,y+5)]))
            if x>110: s.chip(p,tr('Vorher'),58,26)
            if s.width()-x>110: s.chip(p,tr('Nachher'),s.width()-62,26)
        if s.zoom and s.busy: s.chip(p,tr('Vorschau wird berechnet …'),s.width()/2,s.height()-34)
        elif s.zoom and s.msg: s.chip(p,s.msg,s.width()/2,s.height()-34)
    def chip(s,p,t,cx,cy):
        f=p.font(); f.setPixelSize(13); p.setFont(f); w=p.fontMetrics().horizontalAdvance(t)+24; r=QRectF(cx-w/2,cy-14,w,28); p.setPen(Qt.NoPen); p.setBrush(QColor(15,17,19,215)); p.drawRoundedRect(r,14,14); p.setPen(QColor(TXT)); p.drawText(r,Qt.AlignCenter,t)
    def mousePressEvent(s,e):
        if s.pm is None or e.button()!=Qt.LeftButton: return
        q=e.position()
        if not s.zoom:
            r=s.fitRect()
            if r.contains(q.toPoint()): s.c=[(q.x()-r.x())/r.width(),(q.y()-r.y())/r.height()]; s.zoom=True; s.a=None; s._ask()
        elif s.a is not None: s.drag=('split',) if abs(q.x()-s.width()*s.split)<16 else ('pan',q,QPointF(s.off)); s.setCursor(Qt.SplitHCursor if s.drag[0]=='split' else Qt.ClosedHandCursor)
    def mouseMoveEvent(s,e):
        q=e.position()
        if s.drag and s.drag[0]=='split': s.split=min(1,max(0,q.x()/s.width())); s.update()
        elif s.drag: s.off=s.drag[2]+q-s.drag[1]; s.update()
        elif s.zoom: s.setCursor(Qt.SplitHCursor if abs(q.x()-s.width()*s.split)<16 else Qt.OpenHandCursor)
        elif s.pm is not None: s.setCursor(Qt.PointingHandCursor if s.fitRect().contains(q.toPoint()) else Qt.ArrowCursor)
    def mouseReleaseEvent(s,e):
        if s.drag and s.drag[0]=='pan' and s.full and s.off.manhattanLength()>3:
            d=s.dpr(); s.c=[min(1,max(0,s.c[0]-s.off.x()*d/s.full[0])),min(1,max(0,s.c[1]-s.off.y()*d/s.full[1]))]; s._ask()
        s.drag=None; s.setCursor(Qt.OpenHandCursor if s.zoom else Qt.ArrowCursor)
    def mouseDoubleClickEvent(s,e):
        if s.zoom: s.drag=None; s.fit()
    def keyPressEvent(s,e):
        k=e.key()
        if k==Qt.Key_Escape and s.zoom: s.fit()
        elif k in(Qt.Key_Return,Qt.Key_Space) and s.pm is not None and not s.zoom: s.zoom=True; s.a=None; s._ask()
        elif k in(Qt.Key_Left,Qt.Key_Right) and s.zoom: s.split=min(1,max(0,s.split+(.03 if k==Qt.Key_Right else -.03))); s.update()
        else: super().keyPressEvent(e)
    def resizeEvent(s,e): s.refresh()
    def dragEnterEvent(s,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(s,e): s.files.emit([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]); e.acceptProposedAction()
class FilmDelegate(QStyledItemDelegate):
    def sizeHint(s,o,i): return QSize(132,112)
    def paint(s,p,o,i):
        p.save(); p.setRenderHint(QPainter.Antialiasing); p.setRenderHint(QPainter.SmoothPixmapTransform); r=o.rect.adjusted(5,5,-5,-5); sel=o.state&QStyle.State_Selected
        p.setPen(QPen(QColor(ACC),2) if sel else Qt.NoPen); p.setBrush(QColor('#2a2e33' if sel else '#202327')); p.drawRoundedRect(r,6,6); pm=i.data(Qt.UserRole+1); a=QRect(r.x()+5,r.y()+5,r.width()-10,r.height()-29)
        if pm:
            z=(pm.size()/2).scaled(a.size(),Qt.KeepAspectRatio); p.drawPixmap(QRect(a.center()-QPoint(z.width()//2,z.height()//2),z),pm)
        f=p.font(); f.setPixelSize(11); p.setFont(f); p.setPen(QColor(TXT if sel else DIM)); p.drawText(QRect(r.x()+6,r.bottom()-21,r.width()-12,18),Qt.AlignCenter,p.fontMetrics().elidedText(i.data(Qt.DisplayRole),Qt.ElideMiddle,r.width()-12))
        st=i.data(Qt.UserRole+2)
        if st:
            c=QPointF(r.right()-13,r.top()+13); p.setPen(Qt.NoPen); p.setBrush(QColor({'ok':'#3fae6a','err':'#d8574a','run':ACC}[st])); p.drawEllipse(c,9,9); p.setPen(QPen(QColor('#fff'),2,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin)); p.setBrush(Qt.NoBrush)
            if st=='ok': p.drawPolyline(QPolygonF([c+QPointF(-4,0),c+QPointF(-1,3.2),c+QPointF(4,-3)]))
            elif st=='err': p.drawLine(c+QPointF(0,-4),c+QPointF(0,1)); p.drawPoint(c+QPointF(0,4))
            else: p.setBrush(QColor('#1c1407')); p.setPen(Qt.NoPen); [p.drawEllipse(c+QPointF(k*4,0),1.4,1.4) for k in(-1,0,1)]
        p.restore()
