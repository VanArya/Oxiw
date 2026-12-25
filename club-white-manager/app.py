import sys, os, sqlite3, hashlib, secrets, hmac
from datetime import date
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,
    QLabel,QLineEdit,QPushButton,QMessageBox,QTabWidget,QTableWidget,QTableWidgetItem,QComboBox,
    QDoubleSpinBox,QSpinBox,QDateEdit,QTextEdit,QGroupBox,QHeaderView)
from PySide6.QtCore import Qt,QDate
from PySide6.QtGui import QFont

APP_DIR=os.path.join(os.path.expanduser("~"),".club_white_manager")
os.makedirs(APP_DIR,exist_ok=True)
DB=os.path.join(APP_DIR,"club_white.sqlite3")
CATEGORIES_MOVIE=["فیلم ایرانی","سریال ایرانی","فیلم خارجی","سریال خارجی","انیمیشن","آهنگ"]
CATEGORIES_EXTRA=["هندزفری","Aux","کابل شارژر","شارژر","جانبی موبایل","باتری","برقی","نصب","ایرفون","لوازم التحریر","اسباب بازی","فلش","دسته بازی","موس","جانبی کامپیوتر","اسپیکر","سایر"]
TASK_STATUS=["انجام شد","ناقص","انجام نشد"]

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, salt BLOB NOT NULL, password_hash BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS movie_sales(id INTEGER PRIMARY KEY, sale_date TEXT NOT NULL, shift TEXT NOT NULL, customer TEXT, category TEXT NOT NULL, amount REAL NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS extra_sales(id INTEGER PRIMARY KEY, sale_date TEXT NOT NULL, shift TEXT NOT NULL, customer TEXT, category TEXT NOT NULL, amount REAL NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY, expense_date TEXT NOT NULL, category TEXT NOT NULL, amount REAL NOT NULL, notes TEXT);
        CREATE TABLE IF NOT EXISTS checklist(id INTEGER PRIMARY KEY, task_date TEXT NOT NULL, staff TEXT NOT NULL, task_group TEXT NOT NULL, task TEXT NOT NULL, status TEXT NOT NULL, notes TEXT);
        CREATE TABLE IF NOT EXISTS day_markers(id INTEGER PRIMARY KEY, work_date TEXT NOT NULL, marker TEXT NOT NULL, marked_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS sheet_errors(id INTEGER PRIMARY KEY, work_date TEXT NOT NULL, staff TEXT NOT NULL, sheets_total INTEGER NOT NULL, sheets_with_errors INTEGER NOT NULL, errors_total INTEGER NOT NULL, error_type TEXT);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        """)
        c.execute("INSERT OR IGNORE INTO settings VALUES('movie_margin','0.90')")
        c.execute("INSERT OR IGNORE INTO settings VALUES('extra_margin','0.35')")

def has_user():
    with connect() as c: return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]>0

def save_user(username,password):
    salt=secrets.token_bytes(16); digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,250000)
    with connect() as c: c.execute("INSERT INTO users(username,salt,password_hash) VALUES(?,?,?)",(username,salt,digest))

def verify(username,password):
    with connect() as c: row=c.execute("SELECT salt,password_hash FROM users WHERE username=?",(username,)).fetchone()
    return bool(row and hmac.compare_digest(row["password_hash"],hashlib.pbkdf2_hmac("sha256",password.encode(),row["salt"],250000)))

def money(x): return f"{x:,.0f} تومان"

class Auth(QWidget):
    def __init__(self,on_success):
        super().__init__(); self.on_success=on_success
        self.setWindowTitle("ورود امن | مدیریت کلوپ سفید"); self.setFixedWidth(420)
        l=QVBoxLayout(self); title=QLabel("مدیریت کلوپ سفید"); title.setAlignment(Qt.AlignCenter); title.setStyleSheet("font-size:24px;font-weight:bold")
        l.addWidget(title)
        form=QFormLayout(); self.user=QLineEdit(); self.pw=QLineEdit(); self.pw.setEchoMode(QLineEdit.Password)
        form.addRow("نام کاربری",self.user); form.addRow("رمز عبور",self.pw); l.addLayout(form)
        self.btn=QPushButton("ایجاد حساب مدیر" if not has_user() else "ورود")
        self.btn.clicked.connect(self.submit); l.addWidget(self.btn)
        if not has_user(): l.addWidget(QLabel("اولین اجرا: حساب مدیر را ایجاد کنید. رمز در پایگاه داده به‌صورت هش‌شده ذخیره می‌شود."))
    def submit(self):
        u=self.user.text().strip(); p=self.pw.text()
        if len(u)<3 or len(p)<10:
            QMessageBox.warning(self,"اطلاعات نامعتبر","نام کاربری حداقل ۳ و رمز عبور حداقل ۱۰ کاراکتر باشد."); return
        if not has_user():
            try: save_user(u,p)
            except sqlite3.IntegrityError: QMessageBox.warning(self,"خطا","این نام کاربری قبلاً ثبت شده است."); return
            QMessageBox.information(self,"حساب ایجاد شد","حساب مدیر ایجاد شد. اکنون وارد شوید."); self.btn.setText("ورود"); self.pw.clear(); return
        if verify(u,p): self.on_success()
        else: QMessageBox.warning(self,"ورود ناموفق","نام کاربری یا رمز عبور اشتباه است.")

class SalesTab(QWidget):
    def __init__(self,table,category_list):
        super().__init__(); self.table=table; self.categories=category_list
        root=QVBoxLayout(self); box=QGroupBox("ثبت ریز فروش"); f=QFormLayout(box)
        self.dt=QDateEdit(QDate.currentDate()); self.dt.setCalendarPopup(True); self.dt.setDisplayFormat("yyyy-MM-dd")
        self.shift=QComboBox(); self.shift.addItems(["صبح","عصر"])
        self.customer=QLineEdit(); self.customer.setPlaceholderText("اختیاری / شماره یا نام مشتری")
        self.cat=QComboBox(); self.cat.addItems(category_list)
        self.amount=QDoubleSpinBox(); self.amount.setMaximum(999999999); self.amount.setDecimals(0); self.amount.setSuffix(" تومان")
        f.addRow("تاریخ",self.dt); f.addRow("شیفت",self.shift); f.addRow("مشتری",self.customer); f.addRow("دسته‌بندی",self.cat); f.addRow("مبلغ فروش",self.amount)
        b=QPushButton("ثبت فروش"); b.clicked.connect(self.save); f.addRow(b); root.addWidget(box)
        self.grid=QTableWidget(0,6); self.grid.setHorizontalHeaderLabels(["تاریخ","شیفت","مشتری","دسته‌بندی","فروش","شناسه"])
        self.grid.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); root.addWidget(self.grid); self.refresh()
    def save(self):
        if self.amount.value()<=0: QMessageBox.warning(self,"مبلغ","مبلغ باید بیشتر از صفر باشد."); return
        with connect() as c: c.execute(f"INSERT INTO {self.table}(sale_date,shift,customer,category,amount) VALUES(?,?,?,?,?)",(self.dt.date().toString("yyyy-MM-dd"),self.shift.currentText(),self.customer.text().strip(),self.cat.currentText(),self.amount.value()))
        self.amount.setValue(0); self.customer.clear(); self.refresh()
    def refresh(self):
        with connect() as c: rows=c.execute(f"SELECT * FROM {self.table} ORDER BY id DESC LIMIT 300").fetchall()
        self.grid.setRowCount(len(rows))
        for i,r in enumerate(rows):
            for j,v in enumerate([r["sale_date"],r["shift"],r["customer"],r["category"],money(r["amount"]),str(r["id"])]): self.grid.setItem(i,j,QTableWidgetItem(str(v)))

class ExpenseTab(QWidget):
    def __init__(self):
        super().__init__(); l=QVBoxLayout(self); f=QFormLayout(); self.dt=QDateEdit(QDate.currentDate()); self.dt.setCalendarPopup(True)
        self.cat=QLineEdit(); self.cat.setPlaceholderText("اجاره، حقوق، قبض، خرید کالا...")
        self.amount=QDoubleSpinBox(); self.amount.setMaximum(999999999); self.amount.setDecimals(0); self.amount.setSuffix(" تومان")
        self.notes=QLineEdit(); b=QPushButton("ثبت هزینه"); b.clicked.connect(self.save)
        f.addRow("تاریخ",self.dt); f.addRow("دسته هزینه",self.cat); f.addRow("مبلغ",self.amount); f.addRow("توضیحات",self.notes); f.addRow(b); l.addLayout(f)
        self.grid=QTableWidget(0,4); self.grid.setHorizontalHeaderLabels(["تاریخ","دسته","مبلغ","توضیحات"]); self.grid.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l.addWidget(self.grid); self.refresh()
    def save(self):
        if not self.cat.text().strip() or self.amount.value()<=0: QMessageBox.warning(self,"اطلاعات ناقص","دسته هزینه و مبلغ را وارد کنید."); return
        with connect() as c:c.execute("INSERT INTO expenses(expense_date,category,amount,notes) VALUES(?,?,?,?)",(self.dt.date().toString("yyyy-MM-dd"),self.cat.text().strip(),self.amount.value(),self.notes.text()))
        self.amount.setValue(0); self.notes.clear(); self.refresh()
    def refresh(self):
        with connect() as c: rows=c.execute("SELECT * FROM expenses ORDER BY id DESC LIMIT 300").fetchall()
        self.grid.setRowCount(len(rows))
        for i,r in enumerate(rows):
            for j,v in enumerate([r["expense_date"],r["category"],money(r["amount"]),r["notes"]]):self.grid.setItem(i,j,QTableWidgetItem(str(v)))

class Dashboard(QWidget):
    def __init__(self):
        super().__init__(); l=QVBoxLayout(self); l.addWidget(QLabel("نمای کلی عملکرد | مبالغ بر اساس داده‌های ثبت‌شده"))
        self.cards=QLabel(); self.cards.setStyleSheet("font-size:18px;padding:20px;background:#172b3b;color:white;border-radius:12px"); l.addWidget(self.cards)
        self.month=QDateEdit(QDate.currentDate()); self.month.setDisplayFormat("yyyy-MM"); self.month.setCalendarPopup(True); self.month.dateChanged.connect(self.refresh); l.addWidget(self.month)
        self.refresh()
    def refresh(self):
        month=self.month.date().toString("yyyy-MM")
        with connect() as c:
            film=c.execute("SELECT COALESCE(SUM(amount),0) FROM movie_sales WHERE sale_date LIKE ?",(month+"%",)).fetchone()[0]
            extra=c.execute("SELECT COALESCE(SUM(amount),0) FROM extra_sales WHERE sale_date LIKE ?",(month+"%",)).fetchone()[0]
            costs=c.execute("SELECT COALESCE(SUM(amount),0) FROM expenses WHERE expense_date LIKE ?",(month+"%",)).fetchone()[0]
            mm=float(c.execute("SELECT value FROM settings WHERE key='movie_margin'").fetchone()[0]); em=float(c.execute("SELECT value FROM settings WHERE key='extra_margin'").fetchone()[0])
        gross=film*mm+extra*em; balance=gross-costs
        self.cards.setText(f"فروش فیلم و فایل: {money(film)}\nفروش جانبی: {money(extra)}\nسود ناخالص تخمینی: {money(gross)}\nهزینه ثبت‌شده: {money(costs)}\nتراز تخمینی: {money(balance)}")
        self.cards.setToolTip("محاسبه با فرض حاشیه سود تنظیم‌شده؛ هزینه کالا/موجودی و سایر تعهدات فقط در صورت ثبت کامل لحاظ می‌شوند.")

class ChecklistTab(QWidget):
    def __init__(self):
        super().__init__(); l=QVBoxLayout(self); f=QFormLayout(); self.dt=QDateEdit(QDate.currentDate()); self.dt.setCalendarPopup(True); self.staff=QLineEdit(); self.group=QComboBox(); self.group.addItems(["روزانه مشترک","هفتگی مشترک","وظیفه اختصاصی"]); self.task=QLineEdit(); self.status=QComboBox(); self.status.addItems(TASK_STATUS); self.notes=QLineEdit(); b=QPushButton("ثبت وضعیت وظیفه"); b.clicked.connect(self.save)
        for label,w in [("تاریخ",self.dt),("فروشنده",self.staff),("گروه وظیفه",self.group),("شرح وظیفه",self.task),("وضعیت",self.status),("یادداشت/علت",self.notes)]:f.addRow(label,w)
        f.addRow(b); l.addLayout(f)
        self.grid=QTableWidget(0,5); self.grid.setHorizontalHeaderLabels(["تاریخ","فروشنده","نوع","وظیفه","وضعیت"]); self.grid.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l.addWidget(self.grid); self.refresh()
    def save(self):
        if not self.staff.text().strip() or not self.task.text().strip(): QMessageBox.warning(self,"ناقص","نام فروشنده و شرح وظیفه را وارد کنید."); return
        with connect() as c:c.execute("INSERT INTO checklist(task_date,staff,task_group,task,status,notes) VALUES(?,?,?,?,?,?)",(self.dt.date().toString("yyyy-MM-dd"),self.staff.text().strip(),self.group.currentText(),self.task.text().strip(),self.status.currentText(),self.notes.text()))
        self.task.clear(); self.notes.clear(); self.refresh()
    def refresh(self):
        with connect() as c: rows=c.execute("SELECT * FROM checklist ORDER BY id DESC LIMIT 300").fetchall()
        self.grid.setRowCount(len(rows))
        for i,r in enumerate(rows):
            for j,v in enumerate([r["task_date"],r["staff"],r["task_group"],r["task"],r["status"]]):self.grid.setItem(i,j,QTableWidgetItem(str(v)))

class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("کلوپ سفید | سیستم مدیریت"); self.resize(1200,780)
        tabs=QTabWidget(); tabs.addTab(Dashboard(),"داشبورد مالی"); tabs.addTab(SalesTab("movie_sales",CATEGORIES_MOVIE),"ریز فروش فیلم"); tabs.addTab(SalesTab("extra_sales",CATEGORIES_EXTRA),"فروش جانبی"); tabs.addTab(ExpenseTab(),"هزینه‌ها"); tabs.addTab(ChecklistTab(),"نظارت فروشندگان")
        self.setCentralWidget(tabs); self.setStyleSheet("QWidget{font-family:'Segoe UI';font-size:14px} QPushButton{padding:8px;background:#147d92;color:white;border-radius:6px} QLineEdit,QComboBox,QDateEdit,QDoubleSpinBox{padding:5px}")
def main():
    init_db(); app=QApplication(sys.argv); app.setLayoutDirection(Qt.RightToLeft); app.setFont(QFont("Segoe UI",10))
    window=None
    def open_main():
        nonlocal window
        auth.close(); window=Main(); window.show()
    auth=Auth(open_main); auth.show(); sys.exit(app.exec())
if __name__=="__main__": main()
