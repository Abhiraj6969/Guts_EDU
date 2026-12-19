"""The classroom's light desktop workspace. All illustration assets render locally."""
import math

from PySide6.QtCore import Qt, QRectF, QSize, QVariantAnimation, QEasingCurve, QSettings
from PySide6.QtGui import QPainter,QPixmap,QIcon,QColor
from PySide6.QtWidgets import (
    QFrame,QHBoxLayout,QVBoxLayout,QLabel,QLineEdit,QPlainTextEdit,QPushButton,
    QSpinBox,QCheckBox,QScrollArea,QWidget,QBoxLayout,QGraphicsOpacityEffect,QComboBox
)
from focus.distraction_guard import HAS_GW

STYLE="""
QWidget { background: transparent; color:#432f43; font-family:'Segoe UI'; font-size:14px; selection-color:white;selection-background-color:#9e305b; }
QMainWindow,QDialog,QWidget#canvas,QScrollArea,QStackedWidget#pages {background:#faf7f5;border:0}
QFrame#panel,QFrame#nav,QFrame#dock,QFrame#Card {background:white;border:1px solid #e8dfe4;border-radius:19px;padding:0}
QFrame#nav {border-radius:0;border:0;border-bottom:1px solid #eae1e5}
QFrame#dock {border-radius:0;border:0;border-top:1px solid #eae1e5}
QLabel {border:0;background:transparent;padding:0}
QLabel#brand {font-size:21px;letter-spacing:1px;font-weight:800;color:#50243e}
QLabel#step {font-size:13px;font-weight:600;color:#806e79}
QLabel#step[active="true"] {color:#a52b59}
QLabel#heroTitle {font-size:32px;font-weight:700;color:#50243e}
QLabel#heroTitle[compact="true"] {font-size:25px}
QLabel#heroSub {color:#745064;font-size:14px}
QLabel#sectionTitle,QLabel#heading {font-size:19px;font-weight:700;color:#452539}
QLabel#field {font-weight:600;font-size:13px;color:#594654}
QLabel#subtle,QLabel#tag {font-size:13px;color:#735f70}
QLabel#note {color:#276453;background:#e2f5eb;padding:9px 12px;border-radius:10px;font-weight:600}
QLabel#crumb {font-size:17px;font-weight:700;color:#5a2c49}
QLabel#time {color:#854060;font-size:13px;font-weight:600}
QLineEdit,QComboBox,QSpinBox,QPlainTextEdit,QListWidget,QTextBrowser {
    background:#fffeff;border:1px solid #ddcfd8;border-radius:9px;padding:7px 10px;color:#422a40;
    placeholder-text-color:#907f8a; min-height:19px;
}
QLineEdit:hover,QSpinBox:hover,QComboBox:hover,QPlainTextEdit:hover {border:1px solid #bb91a6}
QLineEdit:focus,QSpinBox:focus,QComboBox:focus,QPlainTextEdit:focus,QTextBrowser:focus,QListWidget:focus {border:1px solid #b93669;background:#fffafd}
QComboBox {padding-right:25px}
QComboBox::drop-down {border:0;width:25px}
Choice::down-arrow,Duration::up-arrow,Duration::down-arrow {image:none;width:0;height:0}
Duration::up-button,Duration::down-button {width:26px;border:0;background:transparent}
Duration {padding-right:24px}
QComboBox QAbstractItemView,QMenu {background:white;color:#442b41;border:1px solid #dcced9;selection-background-color:#fae4ee;selection-color:#842144;padding:5px}
QComboBox QAbstractItemView::item {padding:6px}
QPushButton {padding:8px 13px;min-height:18px;border:1px solid #e2d5de;background:#fff;color:#68405b;border-radius:10px;font-weight:600;font-size:13px}
QPushButton:hover {background:#fbedf3;border-color:#ce8fa9;color:#93294f}
QPushButton:pressed {background:#f6d6e4;padding-top:10px;padding-bottom:6px}
QPushButton:focus {border:2px solid #a83261;padding:7px 12px}
QPushButton#primary,QPushButton#start {background:#a92358;color:white;border:1px solid #a92358;font-size:14px;font-weight:700;padding:11px 20px;border-radius:12px}
QPushButton#primary:hover,QPushButton#start:hover {background:#8f1647;border-color:#8f1647}
QPushButton#primary:pressed,QPushButton#start:pressed {background:#73163e}
QPushButton#primary:focus,QPushButton#start:focus {border:2px solid #6d0f39;padding:10px 19px}
QPushButton#secondary {background:#f7edf9;color:#743872;border:1px solid #eedaf0}
QPushButton#secondary:hover {background:#eed8f3}
QPushButton#plain {border:1px solid transparent;color:#922650;background:transparent;padding:5px 9px}
QPushButton#plain:hover {background:#fff0f5}
QPushButton:disabled,QComboBox:disabled,QPushButton#primary:disabled,QPushButton#start:disabled {color:#938690;background:#f4eff2;border-color:#ede5e9}
QCheckBox {spacing:8px;color:#60445a;font-weight:600;font-size:13px}
QCheckBox::indicator {width:16px;height:16px;background:white;border:1px solid #bca7b6;border-radius:5px}
QCheckBox::indicator:checked {background:#ac2759;border:4px solid #f3cada;width:10px;height:10px}
QCheckBox:disabled {color:#948695}
QListWidget {padding:4px;background:white;border-radius:13px;outline:none}
QListWidget::item {color:#60445a;padding:11px 7px;border:0;border-radius:8px}
QListWidget::item:hover {background:#fcf4f7}
QListWidget::item:selected {background:#f8deea;color:#8e1947;font-weight:600}
QTabWidget::pane {border:0;background:transparent}
QTabBar::tab {background:transparent;color:#735e72;padding:9px 18px;border:0;border-bottom:3px solid transparent;font-weight:600}
QTabBar::tab:selected {color:#a52154;border-bottom:3px solid #ac2859}
QTabBar::tab:hover {background:#f9e8f0}
QTextBrowser,QPlainTextEdit#summary {padding:15px;border:1px solid #e9dfe5;background:#fff;border-radius:15px;font-size:15px}
QTextBrowser#transcript {background:#f4ecf7;color:#513456;padding:12px}
QScrollBar:vertical {width:10px;margin:0;background:transparent}
QScrollBar::handle:vertical {background:#d8c3d0;border-radius:4px;min-height:35px}
QScrollBar::handle:vertical:hover {background:#bb8ea5}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent}
QProgressBar {border:0;background:#efdee8;border-radius:3px}
QProgressBar::chunk {background:#bc386b;border-radius:3px}
QSlider::groove:horizontal {height:6px;border-radius:3px;background:#dfd3df}
QSlider::sub-page:horizontal {background:#198069;border-radius:3px}
QSlider::handle:horizontal {width:15px;margin:-5px 0;border-radius:8px;background:#a62354}
QToolTip {background:#fff9fc;color:#50243e;border:1px solid #ddc7d5;padding:7px}
"""

ART="""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="300" viewBox="0 0 500 150">
<circle cx="310" cy="105" r="102" fill="#fac5be"/><path d="M8 150Q62 61 174 128T430 86Q490 37 516 56V150Z" fill="#f1b3bf"/>
<ellipse cx="281" cy="130" rx="201" ry="10" fill="#dc94a5"/>
<g stroke="#56304a" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round">
<g transform="translate(349 8)">
<path d="M56 79Q42 47 20 31M55 75Q52 36 76 13M59 78Q72 47 104 35" fill="none"/>
<path d="M48 62Q15 60 12 19Q45 23 48 62Z" fill="#66b09c"/><path d="M57 53Q43 22 84 3Q88 39 57 53Z" fill="#388577"/>
<path d="M66 68Q68 37 113 32Q104 67 66 68Z" fill="#91ccb0"/>
<path d="M26 35L48 62M72 20L58 51M98 43L67 68" fill="none" stroke-width="1.8"/>
<path d="M29 75L39 120H83L91 75Z" fill="#fff2d9"/><rect x="24" y="68" width="71" height="12" rx="4" fill="#ff9778"/>
<path d="M36 102L42 94L51 103L60 94L69 103L78 94L86 102" stroke="#ed795f" fill="none" stroke-width="4"/>
</g>
<g transform="rotate(-7 210 104)">
<rect x="118" y="86" width="180" height="28" rx="8" fill="#8d497d"/><path d="M139 91H294Q289 101 294 109H139Z" fill="#fff7e6"/>
<rect x="129" y="60" width="169" height="25" rx="6" fill="#62b098"/><path d="M149 65H297Q291 72 297 80H149Z" fill="#fff6df"/>
<path d="M150 74H259M148 99H279" stroke="#ceaa9e" stroke-width="1.4"/>
</g>
<path d="M109 81Q67 96 92 122Q100 131 121 117" fill="none" stroke-width="12"/>
<path d="M109 81Q67 96 92 122Q100 131 121 117" fill="none" stroke="#fff3e6" stroke-width="7"/>
<path d="M101 74H164L160 119Q158 132 132 132T105 119Z" fill="#fffcf2"/>
<ellipse cx="132.5" cy="74" rx="31.5" ry="6" fill="#926050"/>
<path d="M131 116C101 94 132 89 132 99C141 84 161 99 131 116Z" fill="#e25370" stroke="none"/>
<path d="M124 60C109 44 147 47 128 29M139 61Q155 52 145 41" fill="none" stroke="white" stroke-width="4"/>
<path d="M176 106L193 46Q254 52 269 82Q312 43 364 55L350 114Q303 112 261 131Z" fill="#bc3462"/>
<path d="M187 100L199 38Q254 43 268 74Q302 44 360 46L343 107Q286 105 261 125Q240 100 187 100Z" fill="#fff3df"/>
<path d="M198 93L211 27Q254 36 268 69Q298 42 349 35L336 99Q291 99 261 123Q241 97 198 93Z" fill="#fffbf1"/>
<path d="M268 69L261 123" fill="none"/>
<path d="M219 48Q244 54 255 67M216 60Q240 65 252 79M213 72Q230 74 239 83M280 74Q296 62 328 56M279 85Q301 73 326 69M277 96Q298 85 310 84" fill="none" stroke="#c1959c" stroke-width="2.5"/>
<path d="M320 102L317 126L326 120L333 127L336 100Z" fill="#bd295f"/>
<g transform="translate(284 -5) rotate(32)"><rect x="0" y="4" width="14" height="69" rx="4" fill="#ff8a64"/><path d="M0 15H14V24H0Z" fill="#fcf0dd"/><path d="M0 72H14L7 89Z" fill="#ffe4c5"/><path d="M7 27V69" stroke="#ffd2aa"/><path d="M5 84H9L7 89Z" fill="#56304a"/></g>
<path d="M48 77Q12 48 50 35Q73 28 67 48Q61 66 40 52Q24 33 92 18" stroke-dasharray="4 6" stroke-width="1.6" fill="none"/>
<path d="M87 12L117 8L98 30L99 18Z" fill="#fffdf8" stroke-width="1.9"/><path d="M99 18L116 9" stroke-width="1.6"/>
</g></svg>"""

ICONS={
"logo":'<rect width="32" height="32" rx="10" fill="#aa2256"/><path d="M6 9Q12 8 16 12Q19 8 26 9V22Q20 21 16 25Q12 21 6 22Z" fill="#fff5ee"/><path d="M16 12V24" stroke="#aa2256" stroke-width="2"/>',
"course":'<path d="M3 12L16 6L29 12L16 18Z M8 15V22Q16 27 24 22V15M29 13V21" stroke="#9e2555" fill="none" stroke-width="2.4" stroke-linejoin="round"/>',
"controls":'<g stroke="#25725e" fill="none" stroke-width="2.4" stroke-linecap="round"><path d="M5 9H10M16 9H27M5 22H17M23 22H27"/><circle cx="13" cy="9" r="3"/><circle cx="20" cy="22" r="3"/></g>',
"mic":'<g stroke="#98244f" fill="none" stroke-width="2.6" stroke-linecap="round"><rect x="12" y="3" width="8" height="16" rx="4"/><path d="M7 14A9 9 0 0 0 25 14M16 23V28M11 28H21"/></g>',
"file":'<g stroke="#743872" fill="none" stroke-width="2.4" stroke-linejoin="round"><path d="M6 4H19L26 11V28H6ZM19 4V11H26M11 17H21M11 22H18"/></g>',
"clock":'<g stroke="#91274d" fill="none" stroke-width="2.3"><circle cx="16" cy="16" r="12"/><path d="M16 8V16L22 20"/></g>',
}
def pix(svg,size=None):
    if size:svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{size*3}" height="{size*3}" viewBox="0 0 32 32">{ICONS[svg]}</svg>'
    pm=QPixmap()
    pm.loadFromData(svg.encode(),"SVG")
    if size:pm.setDevicePixelRatio(3)
    return pm

def tag(text,name):
    label=QLabel(text)
    label.setObjectName(name)
    return label

class Banner(QFrame):
    def __init__(self):
        super().__init__()
        self.art=pix(ART)
        self.heading=tag("Plan your study session","heroTitle")
        self.desc=tag("Choose a topic. Review your notes. Learn at your own pace.","heroSub")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(27,8,14,8)
        layout.setSpacing(3)
        layout.addStretch()
        layout.addWidget(self.heading)
        layout.addWidget(self.desc)
        layout.addStretch()
        self.phase=0
        self.motion=QVariantAnimation(self)
        self.motion.setStartValue(0.)
        self.motion.setEndValue(math.tau)
        self.motion.setDuration(5600)
        self.motion.setLoopCount(-1)
        self.motion.valueChanged.connect(self.frame)
        self.enabled=True
        self.compact=False
        self.setFixedHeight(116)
    def frame(self,value):
        self.phase=value
        self.update()
    def sync(self):
        if self.enabled and self.isVisible() and not self.window().isMinimized() and self.window().isActiveWindow():
            if self.motion.state()!=QVariantAnimation.Running:self.motion.start()
        else:self.motion.stop()
    def showEvent(self,event):
        super().showEvent(event)
        self.sync()
    def hideEvent(self,event):
        self.motion.stop()
        super().hideEvent(event)
    def resizeEvent(self,event):
        small=self.width()<795 or self.height()<100
        if self.compact!=small:
            self.compact=small
            self.heading.setProperty("compact",small)
            self.heading.style().unpolish(self.heading)
            self.heading.style().polish(self.heading)
        self.desc.setVisible(self.width()>620)
        super().resizeEvent(event)
    def paintEvent(self,event):
        from PySide6.QtGui import QLinearGradient
        p=QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        g=QLinearGradient(0,0,self.width(),0)
        g.setColorAt(0,QColor("#f8e4ef"))
        g.setColorAt(1,QColor("#ffddce"))
        p.setBrush(g)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(self.rect()),21,21)
        space=self.width()-(430 if self.width()>620 else 320)
        if space>155:
            h=min(self.height(),space*.3)
            p.translate(self.width()-h*10/3-14,self.height()-h)
            p.scale(h/150,h/150)
            p.drawPixmap(0,0,500,150,self.art)
            for i,(x,y,c) in enumerate(((167,37,"#ab2c5a"),(332,19,"#a2436e"),(65,109,"#fff9f5"),(470,89,"#fff9f5"))):
                p.save()
                p.translate(x,y+5*math.sin(self.phase+i))
                p.rotate(math.sin(self.phase+i)*16)
                p.setBrush(QColor(c))
                for r in (0,90):
                    p.rotate(r)
                    p.drawEllipse(QRectF(-2.5,-10,5,20))
                p.restore()
        p.end()


def line(*items,spacing=9):
    box=QHBoxLayout()
    box.setContentsMargins(0,0,0,0)
    box.setSpacing(spacing)
    for item in items:
        if item is None:box.addStretch()
        elif isinstance(item,QWidget):box.addWidget(item)
        else:box.addLayout(item,1)
    return box

def field(text,control):
    label=tag(text,"field")
    label.setBuddy(control)
    control.setAccessibleName(text)
    layout=QVBoxLayout()
    layout.setSpacing(4)
    layout.addWidget(label)
    layout.addWidget(control,1)
    return layout

def card(title,icon):
    widget=QFrame()
    widget.setObjectName("panel")
    box=QVBoxLayout(widget)
    box.setContentsMargins(20,16,20,17)
    box.setSpacing(11)
    mark=QLabel()
    mark.setPixmap(pix(icon,23))
    mark.setFixedSize(35,35)
    mark.setAlignment(Qt.AlignCenter)
    color="#fce2ed" if icon=="course" else "#ddf4ec"
    mark.setStyleSheet("background:"+color+";border-radius:11px")
    head=line(mark,tag(title,"sectionTitle"),None)
    box.addLayout(head)
    return widget,box,head

class Choice(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor("#85395c"))
        x,y=self.width()-16,self.height()//2
        p.drawLine(x-4,y-2,x,y+2)
        p.drawLine(x,y+2,x+4,y-2)
        p.end()

class Duration(QSpinBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setPen(QColor("#85395c"))
        x,y=self.width()-14,self.height()//2
        p.drawLine(x-4,y-7,x+4,y-7)
        p.drawLine(x,y-11,x,y-3)
        p.drawLine(x-4,y+7,x+4,y+7)
        p.end()

def setup(w,button,combo):
    profile=w.engine.profile
    w.setWindowTitle("GUTS EDU  ·  Study space")
    w.setWindowIcon(QIcon(pix("logo",64)))
    screen=w.screen().availableGeometry()
    w.resize(min(1180,screen.width()-40),min(850,screen.height()-65))
    canvas=QWidget()
    canvas.setObjectName("canvas")
    area=QVBoxLayout(canvas)
    area.setContentsMargins(0,0,0,0)
    area.setSpacing(0)
    w.setCentralWidget(canvas)
    nav=QFrame()
    nav.setObjectName("nav")
    bar=QHBoxLayout(nav)
    bar.setContentsMargins(27,11,27,11)
    bar.setSpacing(12)
    logo=QLabel()
    logo.setPixmap(pix("logo",35))
    bar.addWidget(logo)
    bar.addWidget(tag("GUTS EDU","brand"))
    bar.addStretch()
    w.stages=[]
    for i,title in enumerate(("Plan","Smart Notes","Classroom","Report")):
        if i:bar.addWidget(tag("—","subtle"))
        number=QLabel(str(i+1))
        number.setAlignment(Qt.AlignCenter)
        number.setFixedSize(26,26)
        caption=tag(title,"step")
        bar.addLayout(line(number,caption,spacing=6))
        w.stages.append((number,caption))
    bar.addStretch()
    w.motion=QCheckBox("Motion")
    w.motion.setToolTip("Animate page changes and the study illustration")
    w.preferences=QSettings(str(w.folder/"display.ini"),QSettings.IniFormat)
    w.motion.setChecked(w.preferences.value("motion",True,type=bool))
    bar.addWidget(w.motion)
    area.addWidget(nav)
    area.addWidget(w.stack,1)
    w.stack.setObjectName("pages")
    setup_page=QWidget()
    root=QVBoxLayout(setup_page)
    root.setSpacing(0)
    root.setContentsMargins(0,0,0,0)
    pane=QWidget()
    pane.setObjectName("canvas")
    w.paper_layout=outer=QVBoxLayout(pane)
    outer.setContentsMargins(28,18,28,16)
    outer.setSpacing(16)
    w.banner=Banner()
    outer.addWidget(w.banner)
    w.fields=QWidget()
    w.card_row=fields=QBoxLayout(QBoxLayout.LeftToRight,w.fields)
    fields.setContentsMargins(0,0,0,0)
    fields.setSpacing(16)
    left_card,left,lh=card("Student & course","course")
    right_card,right,rh=card("Lesson preferences","controls")
    w.panels=(left,right)
    fields.addWidget(left_card,1)
    fields.addWidget(right_card,1)
    outer.addWidget(w.fields,1)
    w.name=QLineEdit(profile.name)
    w.level=QLineEdit(profile.education_level)
    w.institution=QLineEdit(getattr(profile,"institution",""))
    w.institution.setMaxLength(160)
    w.institution.setPlaceholderText("School or college (optional)")
    w.subject,w.topic=QLineEdit(),QLineEdit()
    w.subject.setPlaceholderText("e.g. Biology")
    w.topic.setPlaceholderText("e.g. Photosynthesis")
    load=button("Load last plan",w.load)
    load.setObjectName("plain")
    lh.addWidget(load)
    left.addLayout(line(field("Student name",w.name),field("Class or level",w.level)))
    left.addLayout(field("Institution",w.institution))
    left.addLayout(line(field("Subject",w.subject),field("Topic or chapter",w.topic)))
    w.dictate=QPushButton("Hold to dictate")
    w.dictate.setIcon(QIcon(pix("mic",18)))
    w.dictate.setIconSize(QSize(18,18))
    w.dictate.pressed.connect(w.capture)
    w.dictate.released.connect(w.release)
    w.input_language=combo(["English","Hindi","Hinglish"])
    w.input_language.setAccessibleName("Dictation language")
    left.addLayout(line(tag("Voice input","field"),None,w.input_language,w.dictate))
    w.syllabus=QPlainTextEdit()
    w.syllabus.setPlaceholderText("Paste a topic list or course outline, or leave this blank.")
    w.syllabus.setAccessibleName("Syllabus or outline")
    w.syllabus.setMinimumHeight(62)
    upload=button("Import PDF or text",w.import_file)
    upload.setObjectName("plain")
    upload.setIcon(QIcon(pix("file",17)))
    left.addLayout(line(tag("Syllabus or outline","field"),None,upload))
    left.addWidget(w.syllabus,1)
    w.minutes=Duration()
    w.minutes.setRange(1,480)
    w.minutes.setSuffix(" min")
    w.minutes.setValue(60)
    w.mode=combo(["Detailed","Overview","Custom"])
    langs=["Hinglish","English","Hindi"]
    w.notes=combo(langs,"English")
    w.teaching=combo(langs,profile.language)
    w.delivery_speed=combo(["Natural","Slower","Faster"])
    w.objectives=QLineEdit()
    w.objectives.setPlaceholderText("e.g. Explain the process in my own words")
    w.instructions=QPlainTextEdit()
    w.instructions.setPlaceholderText("Add examples, exam goals or a preferred number of sections.")
    w.instructions.setMinimumHeight(54)
    right.addLayout(line(field("Duration",w.minutes),field("Detail level",w.mode),field("Speaking pace",w.delivery_speed)))
    right.addLayout(line(field("Notes language",w.notes),field("Teaching language",w.teaching)))
    right.addLayout(field("Learning goal",w.objectives))
    right.addLayout(field("Extra instructions",w.instructions))
    w.parent_email=QLineEdit(getattr(profile,"parent_email",""))
    w.parent_phone=QLineEdit(getattr(profile,"parent_phone",""))
    w.parent_email.setPlaceholderText("Optional email")
    w.parent_phone.setPlaceholderText("Optional phone number")
    right.addLayout(line(field("Parent email",w.parent_email),field("Parent WhatsApp",w.parent_phone)))
    alert=tag("For progress reports when a lesson ends or closes early.","subtle")
    alert.setWordWrap(True)
    right.addWidget(alert)
    scroll=QScrollArea()
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setWidget(pane)
    root.addWidget(scroll,1)
    footer=QFrame()
    footer.setObjectName("dock")
    bottom=QHBoxLayout(footer)
    bottom.setContentsMargins(28,13,28,13)
    bottom.setSpacing(20)
    w.focus_opt=QCheckBox("Focus mode")
    w.focus_opt.setEnabled(HAS_GW)
    w.focus_opt.setToolTip("Check active window titles. After three warnings, minimize distractions and return to GUTS EDU.")
    w.status=tag("After 3 distraction warnings, other windows may be minimized." if HAS_GW else "Focus mode is unavailable on this system.","subtle")
    w.status.setTextFormat(Qt.PlainText)
    w.status.setWordWrap(True)
    block=QVBoxLayout()
    block.setSpacing(3)
    block.addWidget(w.focus_opt)
    block.addWidget(w.status)
    bottom.addLayout(block,1)
    w.session_info=tag("","field")
    def update_info():
        w.session_info.setText(f"{w.minutes.value()} min   ·   {w.mode.currentText()}")
    update_info()
    w.minutes.valueChanged.connect(update_info)
    w.mode.currentIndexChanged.connect(update_info)
    bottom.addWidget(w.session_info)
    w.create=button("Prepare Smart Notes    →",w.prepare)
    w.create.setObjectName("primary")
    w.create.setDefault(True)
    bottom.addWidget(w.create)
    root.addWidget(footer)
    w.legacy=button("Open classic tools",w.classic)
    w.legacy.hide()
    w.stack.addWidget(setup_page)
    w.setup_outer=outer
    w.form_area=pane
    w.banner.enabled=w.motion.isChecked()
    w.motion.toggled.connect(lambda on:set_motion(w,on))

def set_motion(w,on):
    w.preferences.setValue("motion",on)
    w.banner.enabled=on
    w.banner.sync()
    if not on:clear_transition(w)

def resize(w):
    if not hasattr(w,"card_row"):return
    narrow=w.width()<990 or (hasattr(w,"studio_rail") and 1280<=w.width()<1320)
    w.card_row.setDirection(QBoxLayout.TopToBottom if narrow else QBoxLayout.LeftToRight)
    compact=w.height()<815
    w.instructions.setFixedHeight(56 if compact else 92)
    w.banner.setFixedHeight(74 if compact else 110)
    w.paper_layout.setContentsMargins(18 if compact else 28,10 if compact else 18,18 if compact else 28,10 if compact else 16)
    w.paper_layout.setSpacing(10 if compact else 16)
    for panel in w.panels:
        panel.setContentsMargins(16 if compact else 20,10 if compact else 16,16 if compact else 20,10 if compact else 17)
        panel.setSpacing(5 if compact else 9)
    for _,caption in w.stages:caption.setVisible(w.width()>=805)
    w.session_info.setVisible(w.width()>=800)

def clear_transition(w):
    if getattr(w,"fade",None):
        w.fade.stop()
        w.fade.deleteLater()
        w.fade=None
    if getattr(w,"fading",None):
        w.fading.setGraphicsEffect(None)
        w.fading=None

def stage(w,*args):
    page=w.stack.currentIndex()
    active=(0,1+w.tabs.currentIndex(),3)[page]
    for i,(badge,caption) in enumerate(w.stages):
        badge.setText("✓" if i<active else str(i+1))
        bg,fg=("#aa2356","white") if i==active else (("#def3e9","#18634e") if i<active else ("#f5eef2","#786474"))
        badge.setStyleSheet(f"background:{bg};color:{fg};border-radius:13px;font-weight:700;font-size:13px")
        caption.setProperty("active",i==active)
        caption.style().unpolish(caption)
        caption.style().polish(caption)
    if getattr(w,"last_stage",None)==active:return
    w.last_stage=active
    clear_transition(w)
    if not w.motion.isChecked() or not w.isVisible() or hasattr(w,"core"):return
    w.fading=w.tabs.currentWidget() if page==1 else w.stack.currentWidget()
    effect=QGraphicsOpacityEffect(w.fading)
    w.fading.setGraphicsEffect(effect)
    w.fade=QVariantAnimation(w)
    w.fade.setStartValue(.65)
    w.fade.setEndValue(1.)
    w.fade.setDuration(210)
    w.fade.setEasingCurve(QEasingCurve.OutCubic)
    w.fade.valueChanged.connect(effect.setOpacity)
    w.fade.finished.connect(lambda:clear_transition(w))
    w.fade.start()

def finish(w):
    w.plot.hide()
    w.figure.hide()
    w.generation_controls(True)
    w.setStyleSheet(STYLE)
    w.begin.setObjectName("start")
    w.create.setObjectName("primary")
    w.review_banner.setObjectName("note")
    w.review_banner.setText("Review your notes, then start teaching when you’re ready.")
    w.time_label.setObjectName("time")
    w.coverage.setObjectName("crumb")
    w.log.setObjectName("transcript")
    w.summary.setObjectName("summary")
    w.quiz_button.setObjectName("secondary")
    w.report_quiz.setObjectName("primary")
    w.stack.widget(1).layout().setContentsMargins(23,12,23,14)
    w.stack.widget(2).layout().setContentsMargins(32,20,32,22)
    w.stack.widget(2).layout().insertWidget(0,tag("Your study report","heroTitle"))
    report=w.stack.widget(2).layout()
    report.setSpacing(14)
    metrics=QHBoxLayout()
    report.insertLayout(1,metrics)
    w.metrics=[]
    for name,bg,fg in (("Active study","#fae3ed","#87244e"),("Acknowledged","#dff5ec","#16614d"),("Revision quiz","#f1e6fa","#633c76")):
        tile=QFrame()
        tile.setStyleSheet("QFrame{background:"+bg+";border-radius:15px;color:"+fg+"}")
        layout=QVBoxLayout(tile)
        layout.setContentsMargins(18,12,18,12)
        layout.addWidget(tag(name,"field"))
        value=tag("","sectionTitle")
        value.setStyleSheet("color:"+fg)
        layout.addWidget(value)
        w.metrics.append(value)
        metrics.addWidget(tile,1)
    w.book.setAccessibleName("Smart notebook")
    w.slide.setAccessibleName("Teaching slide")
    for b in w.findChildren(QPushButton):b.setCursor(Qt.PointingHandCursor)
    for b in w.findChildren(QComboBox):b.setCursor(Qt.PointingHandCursor)
    w.stack.currentChanged.connect(lambda:stage(w))
    w.tabs.currentChanged.connect(lambda:stage(w))
    stage(w)
    resize(w)

