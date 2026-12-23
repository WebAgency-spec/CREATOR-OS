import json, os, sys, urllib.request, urllib.error
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import *

APP = Path(os.environ.get("APPDATA", str(Path.home()))) / "CreatorOS"
CONFIG, DRAFTS = APP / "config.json", APP / "drafts.json"
MODEL = "openai/gpt-oss-120b"
URL = "https://api.groq.com/openai/v1/chat/completions"

QSS = """
QMainWindow, QWidget#root { background:#0b0f18; color:#eef1f8; }
QWidget { font-family:'Segoe UI'; font-size:13px; color:#eef1f8; }
QFrame#side { background:#101624; border-right:1px solid #263147; }
QLabel#brand { font-size:19px; font-weight:800; letter-spacing:1px; }
QLabel#mark { color:#a18aff; font-size:27px; font-weight:900; }
QLabel#eyebrow { color:#8998b2; font-size:10px; font-weight:800; letter-spacing:1.4px; }
QLabel#title { font-size:27px; font-weight:800; color:#f5f6fb; }
QLabel#sub { color:#9aa7bd; font-size:13px; }
QLabel#muted { color:#8998b2; }
QPushButton#nav { text-align:left; padding:12px; border:0; border-radius:9px; color:#aab5c9; background:transparent; font-weight:600; }
QPushButton#nav:hover { background:#1b2638; color:white; }
QPushButton#nav[selected="true"] { background:#302951; color:white; border:1px solid #51447e; }
QFrame#card { background:#151d2c; border:1px solid #29364d; border-radius:14px; }
QFrame#hero { background:#1d1b34; border:1px solid #453b70; border-radius:16px; }
QPushButton#primary { background:#8068ed; color:white; border:0; border-radius:9px; padding:11px 17px; font-weight:700; }
QPushButton#primary:hover { background:#927cf5; }
QPushButton#primary:disabled { background:#40395f; color:#aaa2c9; }
QPushButton#secondary { background:#202b3e; color:#e0e6f2; border:1px solid #35435d; border-radius:9px; padding:10px 14px; font-weight:600; }
QPushButton#secondary:hover { background:#2b3952; }
QLineEdit,QPlainTextEdit,QListWidget { background:#0e1522; border:1px solid #2d3a52; border-radius:9px; padding:11px; color:#eef1f8; selection-background-color:#6552b5; }
QLineEdit:focus,QPlainTextEdit:focus { border:1px solid #8d78f3; }
QListWidget::item { padding:10px; border-radius:7px; }
QListWidget::item:selected { background:#302951; }
QScrollArea { border:0; background:transparent; }
"""

def read(path, fallback):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except Exception: return fallback

def write(path, value):
    APP.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")

class AIWorker(QThread):
    ok, error = Signal(str), Signal(str)
    def __init__(self, key, prompt):
        super().__init__(); self.key, self.prompt = key, prompt
    def run(self):
        body = {"model":MODEL,"temperature":0.8,"messages":[
            {"role":"system","content":"You are Creator OS, a sharp content strategist. Write specific, platform-aware scripts, hooks, captions and ideas. Avoid filler and fake claims. For videos include a strong hook, natural spoken lines, visual suggestions and a concise closing. Match the requested tone."},
            {"role":"user","content":self.prompt}]}
        req = urllib.request.Request(URL, data=json.dumps(body).encode(),
            headers={"Authorization":"Bearer "+self.key.strip(),"Content-Type":"application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=90) as res: data=json.loads(res.read().decode())
            text=data["choices"][0]["message"]["content"].strip()
            if not text: raise ValueError("Groq returned an empty response.")
            self.ok.emit(text)
        except urllib.error.HTTPError as e:
            raw = ""
            try:
                raw = e.read().decode("utf-8", errors="replace").strip()
            except Exception:
                pass
            detail = ""
            try:
                payload = json.loads(raw) if raw else {}
                err = payload.get("error", {}) if isinstance(payload, dict) else {}
                detail = err.get("message", "") if isinstance(err, dict) else str(err)
            except Exception:
                pass
            if not detail:
                detail = raw or str(e)
            request_id = e.headers.get("x-request-id", "") if e.headers else ""
            diagnostic = f"Groq HTTP {e.code} ({e.reason})\\n{detail[:1800]}"
            if request_id:
                diagnostic += f"\\nRequest ID: {request_id}"
            self.error.emit(diagnostic)
        except urllib.error.URLError as e:
            self.error.emit(f"Network error: {e.reason}")
        except Exception as e:
            self.error.emit(f"{type(e).__name__}: {e}")

def tag(text, name="muted"):
    x=QLabel(text); x.setObjectName(name); return x

def make_card():
    x=QFrame(); x.setObjectName("card"); return x

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CREATOR OS"); self.resize(1240,820); self.setMinimumSize(960,660)
        self.settings=read(CONFIG,{}); self.drafts=read(DRAFTS,[]); self.worker=None; self.test_mode=False
        self.buttons={}; self.stack=QStackedWidget()
        root=QWidget(); root.setObjectName("root"); outer=QHBoxLayout(root); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        side=QFrame(); side.setObjectName("side"); side.setFixedWidth(230); sv=QVBoxLayout(side); sv.setContentsMargins(18,24,18,18); sv.setSpacing(8)
        brand=QHBoxLayout(); brand.addWidget(tag("✦","mark")); brand.addWidget(tag("CREATOR OS","brand")); sv.addLayout(brand)
        sv.addWidget(tag("THE CREATOR WORKSPACE","eyebrow")); sv.addSpacing(28)
        for i,(icon,name) in enumerate([("⌂","Overview"),("✦","AI Studio"),("▦","Content planner"),("◇","Ideas library"),("⚙","Settings")]):
            b=QPushButton(f"{icon}    {name}"); b.setObjectName("nav"); b.setProperty("selected","false"); b.clicked.connect(lambda checked=False,n=i:self.go(n)); self.buttons[i]=b; sv.addWidget(b)
        sv.addStretch(); sv.addWidget(tag("LOCAL DESKTOP APP · 0.2.0","eyebrow")); sv.addWidget(tag("Made for creators, not clicks."))
        main=QWidget(); mv=QVBoxLayout(main); mv.setContentsMargins(30,24,30,20); mv.setSpacing(17)
        top=QHBoxLayout(); self.section=tag("OVERVIEW","eyebrow"); top.addWidget(self.section); top.addStretch(); self.badge=tag("○ AI NOT CONNECTED"); top.addWidget(self.badge); mv.addLayout(top); mv.addWidget(self.stack,1)
        outer.addWidget(side); outer.addWidget(main,1); self.setCentralWidget(root); self.setStyleSheet(QSS)
        self.stack.addWidget(self.overview()); self.stack.addWidget(self.studio()); self.stack.addWidget(self.planner()); self.stack.addWidget(self.library()); self.stack.addWidget(self.settings_page())
        self.go(0); self.refresh_connection()

    def page(self,title,subtitle):
        w=QWidget(); v=QVBoxLayout(w); v.setContentsMargins(0,4,0,0); v.setSpacing(9); v.addWidget(tag(title,"title")); v.addWidget(tag(subtitle,"sub")); v.addSpacing(12); return w,v
    def card_label(self,parent,eyebrow,title,desc,button,callback):
        c=make_card(); c.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred); v=QVBoxLayout(c); v.setContentsMargins(18,16,18,16)
        v.addWidget(tag(eyebrow,"eyebrow")); v.addWidget(tag(title,"title")); v.addWidget(tag(desc,"sub"))
        b=QPushButton(button); b.setObjectName("secondary"); b.clicked.connect(callback); v.addWidget(b,alignment=Qt.AlignLeft); return c

    def overview(self):
        w,v=self.page("Good to have you here.","Your creator workspace is ready. What are we making today?")
        hero=QFrame(); hero.setObjectName("hero"); h=QVBoxLayout(hero); h.setContentsMargins(24,22,24,22)
        h.addWidget(tag("YOUR CREATIVE CONTROL ROOM","eyebrow")); h.addWidget(tag("From idea to upload.\nWithout the chaos.","title"))
        h.addWidget(tag("Write better content, organise your ideas and build a consistent publishing workflow.","sub"))
        b=QPushButton("✦   Open AI Studio"); b.setObjectName("primary"); b.setFixedWidth(180); b.clicked.connect(lambda:self.go(1)); h.addWidget(b,alignment=Qt.AlignLeft); v.addWidget(hero)
        row=QHBoxLayout(); row.addWidget(self.card_label(w,"CREATE","AI Studio","Scripts, hooks and captions","Open workspace →",lambda:self.go(1)))
        row.addWidget(self.card_label(w,"ORGANISE","Content planner","Your saved ideas and drafts","Open planner →",lambda:self.go(2))); v.addLayout(row)
        row=QHBoxLayout(); row.addWidget(self.info_card("SAVED DRAFTS",str(len(self.drafts)),"Stored locally on this PC"))
        self.ai_card=self.info_card("AI ENGINE","Not connected","Groq · "+MODEL); row.addWidget(self.ai_card); v.addLayout(row)
        v.addStretch(); v.addWidget(tag("Desktop automation and publishing will be added later, with your approval before public actions.")); return w
    def info_card(self,a,b,c):
        x=make_card(); l=QVBoxLayout(x); l.setContentsMargins(18,16,18,16); l.addWidget(tag(a,"eyebrow")); l.addWidget(tag(b,"title")); l.addWidget(tag(c,"sub")); return x

    def studio(self):
        w,v=self.page("AI Studio","Your creative co-pilot. Give it context and let it build the first draft.")
        c=make_card(); box=QVBoxLayout(c); box.setContentsMargins(18,16,18,16)
        top=QHBoxLayout(); top.addWidget(tag("YOUR CREATIVE BRIEF","eyebrow")); top.addStretch(); top.addWidget(tag("POWERED BY GROQ","eyebrow")); box.addLayout(top)
        self.prompt=QPlainTextEdit(); self.prompt.setPlaceholderText("Tell Creator OS what you're making...\n\nExample: Write a 40-second Reel for WebAgency showing 3 useful Windows tools. Audience: students. Tone: energetic, natural and not cringe. Include visual suggestions."); self.prompt.setMinimumHeight(145); box.addWidget(self.prompt)
        row=QHBoxLayout(); self.generate_btn=QPushButton("✦   Generate content"); self.generate_btn.setObjectName("primary"); self.generate_btn.clicked.connect(self.generate); row.addWidget(self.generate_btn)
        ex=QPushButton("Use example brief"); ex.setObjectName("secondary"); ex.clicked.connect(self.example); row.addWidget(ex)
        cl=QPushButton("Clear"); cl.setObjectName("secondary"); cl.clicked.connect(self.prompt.clear); row.addWidget(cl); row.addStretch(); box.addLayout(row)
        self.ai_status=tag("Ready when you are."); box.addWidget(self.ai_status); v.addWidget(c)
        out=make_card(); ov=QVBoxLayout(out); ov.setContentsMargins(18,16,18,16); head=QHBoxLayout(); head.addWidget(tag("YOUR GENERATED DRAFT","eyebrow")); head.addStretch()
        cp=QPushButton("Copy text"); cp.setObjectName("secondary"); cp.clicked.connect(self.copy); head.addWidget(cp); ov.addLayout(head)
        self.output=QPlainTextEdit(); self.output.setPlaceholderText("Your generated content appears here. Edit it, make it yours, then save it to your planner."); self.output.setMinimumHeight(190); ov.addWidget(self.output)
        save=QPushButton("＋   Save to planner"); save.setObjectName("primary"); save.clicked.connect(self.save_generated); ov.addWidget(save,alignment=Qt.AlignLeft); v.addWidget(out,1); return w

    def planner(self):
        w,v=self.page("Content planner","A simple home for the things you want to make next.")
        c=make_card(); a=QVBoxLayout(c); a.setContentsMargins(18,16,18,16); a.addWidget(tag("ADD A CONTENT IDEA","eyebrow"))
        self.draft_title=QLineEdit(); self.draft_title.setPlaceholderText("e.g. Reel about useful free creator tools"); a.addWidget(self.draft_title)
        row=QHBoxLayout(); self.platform=QLineEdit("Instagram"); self.platform.setMaximumWidth(180); row.addWidget(self.platform)
        b=QPushButton("＋   Save draft"); b.setObjectName("primary"); b.clicked.connect(self.add_draft); row.addWidget(b); row.addStretch(); a.addLayout(row); v.addWidget(c)
        d=make_card(); dv=QVBoxLayout(d); dv.setContentsMargins(18,16,18,16); head=QHBoxLayout(); self.draft_count=tag("YOUR SAVED DRAFTS","eyebrow"); head.addWidget(self.draft_count); head.addStretch()
        rem=QPushButton("Remove selected"); rem.setObjectName("secondary"); rem.clicked.connect(self.remove_draft); head.addWidget(rem); dv.addLayout(head)
        self.draft_list=QListWidget(); self.draft_list.setMinimumHeight(230); dv.addWidget(self.draft_list); v.addWidget(d,1); self.refresh_drafts(); return w

    def library(self):
        w,v=self.page("Ideas library","A few starting points when the blank page wins.")
        for title,desc in [("Teach something tiny","A quick tutorial that solves one annoying problem."),("Behind the scenes","Show how a project went from rough idea to finished result."),("One tool worth knowing","Introduce a genuinely useful app, shortcut or website."),("Myth vs. reality","Take a common tech assumption and test it."),("Build in public","Share a small milestone, a mistake and what you learned.")]:
            c=make_card(); row=QHBoxLayout(c); row.setContentsMargins(16,12,16,12); col=QVBoxLayout(); col.addWidget(QLabel(title)); col.addWidget(tag(desc,"sub")); row.addLayout(col,1)
            b=QPushButton("Use idea"); b.setObjectName("secondary"); b.clicked.connect(lambda checked=False,t=title,d=desc:self.use_idea(t,d)); row.addWidget(b); v.addWidget(c)
        v.addStretch(); return w

    def settings_page(self):
        w,v=self.page("Settings","Connect your AI engine. Your API key stays on this computer.")
        c=make_card(); box=QVBoxLayout(c); box.setContentsMargins(20,18,20,20)
        box.addWidget(tag("GROQ API CONNECTION","eyebrow")); box.addWidget(tag("Add your API key","title"))
        box.addWidget(tag("Create a key in the Groq Console, then paste it below. Never share it in chat or commit it to GitHub.","sub"))
        self.key=QLineEdit(self.settings.get("groq_api_key","")); self.key.setPlaceholderText("gsk_..."); self.key.setEchoMode(QLineEdit.Password); box.addWidget(self.key)
        row=QHBoxLayout(); save=QPushButton("Save API key"); save.setObjectName("primary"); save.clicked.connect(self.save_key); row.addWidget(save)
        self.show_key=QPushButton("Show key"); self.show_key.setObjectName("secondary"); self.show_key.setCheckable(True); self.show_key.toggled.connect(lambda on:self.key.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password)); row.addWidget(self.show_key)
        test=QPushButton("Test connection"); test.setObjectName("secondary"); test.clicked.connect(self.test); row.addWidget(test); row.addStretch(); box.addLayout(row)
        box.addWidget(tag("Model: "+MODEL)); box.addWidget(tag("Local settings: "+str(CONFIG))); box.addWidget(tag("Your key is not embedded in the executable or uploaded to GitHub.")); v.addWidget(c); v.addStretch(); return w

    def go(self,n):
        self.stack.setCurrentIndex(n); self.section.setText(["OVERVIEW","AI STUDIO","CONTENT PLANNER","IDEAS LIBRARY","SETTINGS"][n])
        for i,b in self.buttons.items():
            b.setProperty("selected","true" if i==n else "false"); b.style().unpolish(b); b.style().polish(b)
    def refresh_connection(self):
        connected=bool(self.settings.get("groq_api_key","").strip()); self.badge.setText("●  GROQ KEY SAVED" if connected else "○  AI NOT CONNECTED")
        self.badge.setStyleSheet("color:#62d6a2;font-weight:700" if connected else "color:#9aa7bd")
        if hasattr(self,"ai_card"):
            self.ai_card.findChildren(QLabel)[1].setText("Key saved" if connected else "Not connected")
    def save_key(self):
        self.settings["groq_api_key"]=self.key.text().strip()
        try: write(CONFIG,self.settings); self.refresh_connection(); QMessageBox.information(self,"Creator OS","API key saved locally.")
        except OSError as e: QMessageBox.critical(self,"Save failed",str(e))
    def test(self):
        if not self.key.text().strip(): QMessageBox.warning(self,"API key missing","Paste your Groq API key first."); return
        self.settings["groq_api_key"]=self.key.text().strip(); self.test_mode=True; self.run_ai("Reply with exactly: Creator OS connection successful.")
    def generate(self):
        if not self.settings.get("groq_api_key","").strip():
            QMessageBox.warning(self,"Connect AI first","Open Settings and add your Groq API key."); self.go(4); return
        prompt=self.prompt.toPlainText().strip()
        if not prompt: QMessageBox.information(self,"Brief needed","Tell Creator OS what you want to make first."); return
        self.test_mode=False; self.run_ai(prompt)
    def run_ai(self,prompt):
        if self.worker and self.worker.isRunning(): return
        key=self.key.text().strip() if hasattr(self,"key") else self.settings.get("groq_api_key","")
        self.generate_btn.setEnabled(False); self.ai_status.setText("Creator OS is thinking…")
        self.worker=AIWorker(key,prompt); self.worker.ok.connect(self.ai_ok); self.worker.error.connect(self.ai_error); self.worker.start()
    def ai_ok(self,text):
        self.generate_btn.setEnabled(True)
        if self.test_mode:
            QMessageBox.information(self,"Connection successful","Groq is connected and responding."); self.ai_status.setText("Groq connection successful."); self.test_mode=False; return
        self.output.setPlainText(text); self.ai_status.setText("Draft generated. Edit it until it sounds like you.")
    def ai_error(self,error):
        self.generate_btn.setEnabled(True); self.test_mode=False; self.ai_status.setText("Request did not complete."); QMessageBox.critical(self,"AI request failed",error)
    def example(self):
        self.prompt.setPlainText("Create a 40-second Instagram Reel for WebAgency about a genuinely useful Windows 10 trick. Give me a punchy hook, natural spoken script, shot-by-shot visual suggestions, on-screen text and a short caption. Tone: energetic, smart and not cringe.")
    def copy(self):
        QApplication.clipboard().setText(self.output.toPlainText()); self.ai_status.setText("Draft copied to clipboard.")
    def save_generated(self):
        text=self.output.toPlainText().strip()
        if not text: return
        title=next((x.strip() for x in text.splitlines() if x.strip()),"AI content")
        self.drafts.append({"platform":"Instagram","title":title[:100],"content":text}); self.persist(); self.go(2)
    def add_draft(self):
        title=self.draft_title.text().strip()
        if not title: return
        self.drafts.append({"platform":self.platform.text().strip() or "Other","title":title,"content":""}); self.draft_title.clear(); self.persist()
    def persist(self):
        try: write(DRAFTS,self.drafts); self.refresh_drafts()
        except OSError as e: QMessageBox.critical(self,"Could not save draft",str(e))
    def refresh_drafts(self):
        if not hasattr(self,"draft_list"): return
        self.draft_list.clear()
        for item in self.drafts:
            if isinstance(item,str): text=item
            else: text=f"{item.get('platform','Other')}   ·   {item.get('title','Untitled')}"
            self.draft_list.addItem(text)
        self.draft_count.setText(f"YOUR SAVED DRAFTS  ·  {len(self.drafts)}")
    def remove_draft(self):
        row=self.draft_list.currentRow()
        if row<0: return
        self.drafts.pop(row); self.persist()
    def use_idea(self,title,desc):
        self.go(1); self.prompt.setPlainText(f"Create a content idea using this direction: {title}. {desc} Give me 3 specific angles, hooks and a recommended format.")

def main():
    app=QApplication(sys.argv); app.setApplicationName("Creator OS"); app.setFont(QFont("Segoe UI",10))
    window=Window(); window.show(); sys.exit(app.exec())

if __name__=="__main__": main()
