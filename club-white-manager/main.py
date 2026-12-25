# -*- coding: utf-8 -*-
"""Oxiw Manager - Persian desktop management for Club White.
Local-first SQLite application. Financial estimates use the workbook's margins:
film/media 90%, side goods 35%. These are contribution estimates, not audited net profit.
"""
import os, sys, sqlite3, hashlib, secrets, csv, json, traceback
from datetime import date, datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
APP_NAME = "Oxiw Manager"
BASE = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "OxiwManager")
os.makedirs(BASE, exist_ok=True)
DB = os.path.join(BASE, "oxiw_manager.db")
FILM_MARGIN, SIDE_MARGIN = .90, .35
FILM_CATS = {"فیلم", "سریال", "محتوای فیلم و سریال", "فیلم ایرانی", "فیلم خارجی", "سریال ایرانی", "سریال خارجی", "انیمیشن"}
SIDE_CATS = {"جانبی", "لوازم جانبی", "جانبی موبایل", "کامپیوتر", "لوازم‌التحریر", "سایر"}
STATUS = ["انجام شد", "ناقص", "انجام نشد"]
DAILY_TASKS = ["طی‌کشی و جارو کردن فضای داخلی و بیرونی مغازه","تمیز کردن شیشه سکوریت و شیشه‌های ویترین‌ها","گردگیری آلبوم‌ها","گردگیری میز سیستم","بررسی و اجرای موارد اعلام‌شده روزانه توسط مدیریت"]
WEEKLY_TASKS = ["بارگذاری حداقل ۲ آگهی هفتگی در دیوار","دانلود و جمع‌آوری فیلم‌ها و سریال‌های ایرانی","ثبت و بارگذاری فیلم‌ها و سریال‌ها در سایت","اطلاع‌رسانی و بارگذاری محتوای روزانه اعلام‌شده توسط مدیریت در تلگرام و روبیکا","بررسی کسری اجناس و ارائه گزارش موجودی و کمبودها"]
STAFF_TASKS = {"علی":["گردگیری پرینتر کوچک و بزرگ","گردگیری یک قفسه انتهایی و نصف رگال","تمیز کردن تلویزیون‌ها و میزهای مربوط به آن‌ها"],"شهاب":["گردگیری کیس‌ها و مانیتورها","تمیز کردن یک ویترین و نصف دیگر رگال","تمیز کردن و گردگیری قسمت‌های چوبی مغازه"]}
def conn():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
 c.executescript("""
 CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY,salt TEXT,phash TEXT);
 CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,day TEXT,shift TEXT,category TEXT,amount REAL,customers INTEGER,staff TEXT,source TEXT DEFAULT 'manual');
 CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY,day TEXT,title TEXT,amount REAL,source TEXT DEFAULT 'manual');
 CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY,period TEXT,day TEXT,staff TEXT,task TEXT,status TEXT,note TEXT);
 CREATE TABLE IF NOT EXISTS errorstats(id INTEGER PRIMARY KEY,period TEXT,staff TEXT,total_slips INTEGER,bad_slips INTEGER,total_errors INTEGER,error_type TEXT);
 CREATE TABLE IF NOT EXISTS monthly(id INTEGER PRIMARY KEY,month TEXT,year INTEGER,film REAL,side REAL,expenses REAL,source TEXT);
 CREATE TABLE IF NOT EXISTS imported_files(name TEXT PRIMARY KEY,imported_at TEXT);
 """); return c
def hashpw(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),s.encode(),260000).hex()
def money(n): return f"{n:,.0f} تومان"
def norm_date(s):
 s=str(s or "").strip().replace("/",".").replace("-",".")
 return s
class App:
 def __init__(self,root):
  self.root=root; self.db=conn(); root.title(APP_NAME+" | مدیریت کلوپ سفید"); root.geometry("1220x800");root.minsize(980,650)
  self.style=ttk.Style(); self.style.configure("Treeview",rowheight=27); self.login()
 def clear(self):
  for w in self.root.winfo_children():w.destroy()
 def login(self):
  self.clear(); f=ttk.Frame(self.root,padding=40);f.place(relx=.5,rely=.5,anchor="center")
  ttk.Label(f,text=APP_NAME,font=("Segoe UI",25,"bold")).grid(row=0,column=0,columnspan=2,pady=8)
  ttk.Label(f,text="سامانه مدیریت و تحلیل مالی کلوپ سفید",font=("Segoe UI",13)).grid(row=1,column=0,columnspan=2,pady=8)
  ttk.Label(f,text="نام کاربری مدیر").grid(row=2,column=0,padx=8,pady=6);self.u=ttk.Entry(f,width=30);self.u.grid(row=2,column=1)
  ttk.Label(f,text="رمز عبور (حداقل ۸ کاراکتر)").grid(row=3,column=0,padx=8,pady=6);self.p=ttk.Entry(f,width=30,show="*");self.p.grid(row=3,column=1)
  ttk.Button(f,text="ورود / ایجاد مدیر اولیه",command=self.auth).grid(row=4,column=0,columnspan=2,sticky="ew",pady=14)
  ttk.Label(f,text="اطلاعات در همین رایانه و پایگاه داده محلی ذخیره می‌شود.",foreground="#666").grid(row=5,column=0,columnspan=2)
 def auth(self):
  u=self.u.get().strip();p=self.p.get();row=self.db.execute("SELECT salt,phash FROM users WHERE username=?",(u,)).fetchone()
  if len(u)<3 or len(p)<8:messagebox.showerror("خطا","نام کاربری حداقل ۳ و رمز حداقل ۸ کاراکتر باشد.");return
  if row:
   if not secrets.compare_digest(hashpw(p,row["salt"]),row["phash"]):messagebox.showerror("خطا","نام کاربری یا رمز اشتباه است.");return
  else:
   if self.db.execute("SELECT COUNT(*) FROM users").fetchone()[0]:messagebox.showerror("خطا","حساب مدیر قبلاً ایجاد شده؛ برای ورود نام درست را وارد کنید.");return
   s=secrets.token_hex(16);self.db.execute("INSERT INTO users VALUES(?,?,?)",(u,s,hashpw(p,s)));self.db.commit()
  self.home()
 def home(self):
  self.clear();bar=ttk.Frame(self.root,padding=10);bar.pack(fill="x")
  ttk.Label(bar,text=APP_NAME,font=("Segoe UI",20,"bold")).pack(side="right");ttk.Label(bar,text="کلوپ سفید | گزارش‌گیری، مالی، فروش و نظارت").pack(side="right",padx=18)
  ttk.Button(bar,text="خروج امن",command=self.login).pack(side="left");ttk.Button(bar,text="پشتیبان‌گیری DB",command=self.backup).pack(side="left",padx=5)
  nb=ttk.Notebook(self.root);nb.pack(fill="both",expand=True,padx=10,pady=8);self.pages={}
  for n in ["نمای کلی و تحلیل","ثبت فروش روزانه","ثبت هزینه","گزارش ماهانه","عملکرد فروشندگان","چک‌لیست نظارت","ورود اطلاعات از Excel","خروجی و پشتیبان"]:
   f=ttk.Frame(nb,padding=12);nb.add(f,text=n);self.pages[n]=f
  self.dashboard();self.sales_page();self.exp_page();self.month_page();self.staff_page();self.check_page();self.import_page();self.export_page()
 def tree(self,parent,cols,height=12):
  wrap=ttk.Frame(parent);wrap.pack(fill="both",expand=True,pady=8);t=ttk.Treeview(wrap,columns=cols,show="headings",height=height)
  for c in cols:t.heading(c,text=c);t.column(c,width=130,anchor="center")
  sy=ttk.Scrollbar(wrap,orient="vertical",command=t.yview);t.configure(yscrollcommand=sy.set);t.pack(side="left",fill="both",expand=True);sy.pack(side="right",fill="y");return t
 def add_form(self,parent,fields):
  f=ttk.Frame(parent);f.pack(fill="x",anchor="e",pady=5);out={}
  for i,(label,kind,values) in enumerate(fields):
   ttk.Label(f,text=label).grid(row=0,column=i,padx=4)
   w=ttk.Combobox(f,values=values,state="readonly",width=17) if kind=="combo" else ttk.Entry(f,width=19)
   w.grid(row=1,column=i,padx=4,pady=4)
   if kind=="combo":w.set(values[0])
   if label=="تاریخ":w.insert(0,date.today().isoformat())
   out[label]=w
  return out
 def val(self,form,key):return form[key].get().strip()
 def dashboard(self):
  p=self.pages["نمای کلی و تحلیل"];self.kpi=ttk.Label(p,font=("Segoe UI",15),justify="right");self.kpi.pack(anchor="e",fill="x",pady=10)
  ttk.Button(p,text="به‌روزرسانی تحلیل",command=self.refresh_dashboard).pack(anchor="e")
  self.insights=tk.Text(p,height=8,wrap="word",font=("Segoe UI",11));self.insights.pack(fill="x",pady=6)
  self.dt=self.tree(p,["ماه","فروش فیلم","فروش جانبی","سود مشارکتی تخمینی","هزینه","تراز تخمینی"],8);self.refresh_dashboard()
 def refresh_dashboard(self):
  film=self.db.execute("SELECT COALESCE(SUM(amount),0) FROM sales WHERE category IN ('فیلم','سریال','محتوای فیلم و سریال','فیلم ایرانی','فیلم خارجی','سریال ایرانی','سریال خارجی','انیمیشن')").fetchone()[0]
  side=self.db.execute("SELECT COALESCE(SUM(amount),0) FROM sales WHERE category NOT IN ('فیلم','سریال','محتوای فیلم و سریال','فیلم ایرانی','فیلم خارجی','سریال ایرانی','سریال خارجی','انیمیشن')").fetchone()[0]
  exp=self.db.execute("SELECT COALESCE(SUM(amount),0) FROM expenses").fetchone()[0];contrib=film*FILM_MARGIN+side*SIDE_MARGIN;bal=contrib-exp
  self.kpi.config(text=f"فروش ثبت‌شده: {money(film+side)}    |    سهم سود محاسباتی: {money(contrib)}\nهزینه‌های ثبت‌شده: {money(exp)}    |    تراز پس از هزینه: {money(bal)}")
  rows=self.db.execute("SELECT substr(day,1,7) m, SUM(CASE WHEN category IN ('فیلم','سریال','محتوای فیلم و سریال','فیلم ایرانی','فیلم خارجی','سریال ایرانی','سریال خارجی','انیمیشن') THEN amount ELSE 0 END) f,SUM(CASE WHEN category NOT IN ('فیلم','سریال','محتوای فیلم و سریال','فیلم ایرانی','فیلم خارجی','سریال ایرانی','سریال خارجی','انیمیشن') THEN amount ELSE 0 END) s FROM sales GROUP BY m ORDER BY m").fetchall()
  for x in self.dt.get_children():self.dt.delete(x)
  for r in rows:
   e=self.db.execute("SELECT COALESCE(SUM(amount),0) FROM expenses WHERE substr(day,1,7)=?",(r["m"],)).fetchone()[0];c=r["f"]*.9+r["s"]*.35
   self.dt.insert("","end",values=(r["m"],money(r["f"]),money(r["s"]),money(c),money(e),money(c-e)))
  texts=[]
  if not rows:texts.append("هنوز داده‌ای ثبت نشده است. برای شروع، فایل‌های Excel خود را از بخش ورود اطلاعات وارد کنید.")
  if film+side:texts.append(f"ترکیب فروش: فیلم/محتوا {film/(film+side)*100:.1f}% و جانبی {side/(film+side)*100:.1f}% از کل فروش.")
  if bal<0:texts.append("تراز محاسباتی منفی است؛ هزینه‌های ثبت‌شده از سود مشارکتی تخمینی بیشتر است. هزینه‌های ناقص یا فروش ثبت‌نشده می‌تواند نتیجه را تغییر دهد.")
  else:texts.append("تراز محاسباتی مثبت است؛ این عدد پس از هزینه‌های ثبت‌شده است و لزوماً سود خالص حسابداری نیست.")
  texts.append("تحلیل خودکار مبتنی بر داده‌های برنامه است و از مدل هوش مصنوعی آنلاین استفاده نمی‌کند. حاشیه‌های محاسبه: فیلم ۹۰٪ و جانبی ۳۵٪ مطابق فایل اکسل.")
  self.insights.delete("1.0","end");self.insights.insert("end","\n".join(texts))
 def sales_page(self):
  p=self.pages["ثبت فروش روزانه"];self.sf=self.add_form(p,[("تاریخ","entry",None),("شیفت","combo",["صبح","عصر"]),("نوع فروش","combo",["فیلم","جانبی","خدمات/نصب","موسیقی/فایل","سایر"]),("مبلغ تومان","entry",None),("تعداد مشتری","entry",None),("فروشنده","combo",["محمدی","ملایی","رفیعی","یاسین","علی","شهاب","سایر"])])
  ttk.Button(p,text="ثبت فروش",command=self.save_sale).pack(anchor="e");self.st=self.tree(p,["تاریخ","شیفت","نوع","مبلغ","مشتری","فروشنده"],10);self.refresh_sales()
 def save_sale(self):
  try:
   day=norm_date(self.val(self.sf,"تاریخ"));a=float(self.val(self.sf,"مبلغ تومان"));c=int(self.val(self.sf,"تعداد مشتری") or 1)
   if a<0 or c<0:raise ValueError()
   self.db.execute("INSERT INTO sales(day,shift,category,amount,customers,staff) VALUES(?,?,?,?,?,?)",(day,self.val(self.sf,"شیفت"),self.val(self.sf,"نوع فروش"),a,c,self.val(self.sf,"فروشنده")));self.db.commit();self.refresh_sales();self.refresh_dashboard()
  except:messagebox.showerror("ورودی نامعتبر","تاریخ، مبلغ عددی و تعداد مشتری را بررسی کنید.")
 def refresh_sales(self):
  for x in self.st.get_children():self.st.delete(x)
  for r in self.db.execute("SELECT day,shift,category,amount,customers,staff FROM sales ORDER BY id DESC LIMIT 500"):self.st.insert("","end",values=(r["day"],r["shift"],r["category"],money(r["amount"]),r["customers"],r["staff"]))
 def exp_page(self):
  p=self.pages["ثبت هزینه"];self.ef=self.add_form(p,[("تاریخ","entry",None),("عنوان هزینه","entry",None),("مبلغ تومان","entry",None)])
  ttk.Button(p,text="ثبت هزینه",command=self.save_exp).pack(anchor="e");self.et=self.tree(p,["تاریخ","عنوان","مبلغ"],10);self.refresh_exp()
 def save_exp(self):
  try:
   a=float(self.val(self.ef,"مبلغ تومان"));title=self.val(self.ef,"عنوان هزینه")
   if a<0 or not title:raise ValueError()
   self.db.execute("INSERT INTO expenses(day,title,amount) VALUES(?,?,?)",(norm_date(self.val(self.ef,"تاریخ")),title,a));self.db.commit();self.refresh_exp();self.refresh_dashboard()
  except:messagebox.showerror("خطا","عنوان و مبلغ معتبر وارد کنید.")
 def refresh_exp(self):
  for x in self.et.get_children():self.et.delete(x)
  for r in self.db.execute("SELECT day,title,amount FROM expenses ORDER BY id DESC LIMIT 500"):self.et.insert("","end",values=(r["day"],r["title"],money(r["amount"])))
 def month_page(self):
  p=self.pages["گزارش ماهانه"];ttk.Label(p,text="گزارش از داده‌های روزانه و نیز ردیف‌های واردشده از شیت حسابداری ماهانه",font=("Segoe UI",11)).pack(anchor="e")
  self.mt=self.tree(p,["ماه/سال","فروش فیلم","فروش جانبی","هزینه","سود مشارکتی","تراز"],12);self.refresh_month()
 def refresh_month(self):
  for x in self.mt.get_children():self.mt.delete(x)
  months=self.db.execute("SELECT month,year,film,side,expenses FROM monthly ORDER BY year,month").fetchall()
  for r in months:self.mt.insert("","end",values=(f"{r['month']} {r['year']}",money(r["film"]),money(r["side"]),money(r["expenses"]),money(r["film"]*.9+r["side"]*.35),money(r["film"]*.9+r["side"]*.35-r["expenses"])))
  daily=self.db.execute("SELECT substr(day,1,7) m,SUM(CASE WHEN category IN ('فیلم','سریال','محتوای فیلم و سریال','فیلم ایرانی','فیلم خارجی','سریال ایرانی','سریال خارجی','انیمیشن') THEN amount ELSE 0 END) f,SUM(CASE WHEN category NOT IN ('فیلم','سریال','محتوای فیلم و سریال','فیلم ایرانی','فیلم خارجی','سریال ایرانی','سریال خارجی','انیمیشن') THEN amount ELSE 0 END) s FROM sales GROUP BY m").fetchall()
  for r in daily:
   e=self.db.execute("SELECT COALESCE(SUM(amount),0) FROM expenses WHERE substr(day,1,7)=?",(r["m"],)).fetchone()[0];c=r["f"]*.9+r["s"]*.35
   self.mt.insert("","end",values=(r["m"],money(r["f"]),money(r["s"]),money(e),money(c),money(c-e)))
 def staff_page(self):
  p=self.pages["عملکرد فروشندگان"];ttk.Label(p,text="مقایسه بر اساس فروش ثبت‌شده به نام فروشنده؛ فروشنده نامشخص/سایر قابل تفکیک نیست.").pack(anchor="e")
  self.pt=self.tree(p,["فروشنده","فروش کل","سهم سود تخمینی","مشتریان","میانگین خرید","تعداد خطاهای برگه"],12);self.refresh_staff()
 def refresh_staff(self):
  for x in self.pt.get_children():self.pt.delete(x)
  for r in self.db.execute("SELECT staff,SUM(amount) a,SUM(customers) c,AVG(CASE WHEN customers>0 THEN amount*1.0/customers END) avg FROM sales GROUP BY staff ORDER BY a DESC"):
   film=r["a"]*.9;side=r["a"]*.35;contrib=film if r["staff"] else 0
   errs=self.db.execute("SELECT COALESCE(SUM(total_errors),0) FROM errorstats WHERE staff=?",(r["staff"],)).fetchone()[0]
   self.pt.insert("","end",values=(r["staff"],money(r["a"]),money(contrib),r["c"],money(r["avg"] or 0),errs))
  ttk.Button(self.pages["عملکرد فروشندگان"],text="ثبت خطاهای فروش",command=self.error_dialog).pack(anchor="e")
 def error_dialog(self):
  w=tk.Toplevel(self.root);w.title("ثبت آمار خطای فروش");w.geometry("520x320");f=ttk.Frame(w,padding=15);f.pack(fill="both",expand=True)
  fields={}
  for i,(lab,default) in enumerate([("دوره",date.today().strftime("%Y-%m")) ,("فروشنده","علی"),("تعداد کل برگه‌ها","0"),("برگه‌های دارای خطا","0"),("تعداد کل خطاها","0"),("نوع خطا/توضیح","")]):
   ttk.Label(f,text=lab).grid(row=i,column=0,pady=5);e=ttk.Entry(f,width=32);e.insert(0,str(default));e.grid(row=i,column=1);fields[lab]=e
  def save():
   try:
    vals=[fields[x].get() for x in fields];self.db.execute("INSERT INTO errorstats(period,staff,total_slips,bad_slips,total_errors,error_type) VALUES(?,?,?,?,?,?)",(vals[0],vals[1],int(vals[2]),int(vals[3]),int(vals[4]),vals[5]));self.db.commit();self.refresh_staff();w.destroy()
   except:messagebox.showerror("خطا","اعداد را بررسی کنید.")
  ttk.Button(f,text="ثبت",command=save).grid(row=7,column=0,columnspan=2)
 def check_page(self):
  p=self.pages["چک‌لیست نظارت"];self.cf=self.add_form(p,[("دوره/تاریخ","entry",None),("فروشنده","combo",["علی","شهاب","محمدی","ملایی","رفیعی","یاسین"]),("بخش","combo",["روزانه","هفتگی","اختصاصی"]),("وظیفه","combo",DAILY_TASKS+WEEKLY_TASKS+STAFF_TASKS["علی"]+STAFF_TASKS["شهاب"]),("وضعیت","combo",STATUS),("توضیحات","entry",None)])
  ttk.Button(p,text="ثبت وضعیت وظیفه",command=self.save_check).pack(anchor="e");self.ct=self.tree(p,["دوره","فروشنده","بخش","وظیفه","وضعیت","توضیحات"],10);self.refresh_checks()
 def save_check(self):
  try:
   x=(self.val(self.cf,"دوره/تاریخ"),self.val(self.cf,"فروشنده"),self.val(self.cf,"بخش"),self.val(self.cf,"وظیفه"),self.val(self.cf,"وضعیت"),self.val(self.cf,"توضیحات"))
   self.db.execute("INSERT INTO checks(period,staff,day,task,status,note) VALUES(?,?,?,?,?,?)",(x[0],x[1],x[0],x[3],x[4],x[5]));self.db.commit();self.refresh_checks()
  except:messagebox.showerror("خطا","ثبت وضعیت ناموفق بود.")
 def refresh_checks(self):
  for x in self.ct.get_children():self.ct.delete(x)
  for r in self.db.execute("SELECT period,staff,task,status,note FROM checks ORDER BY id DESC LIMIT 500"):self.ct.insert("","end",values=(r["period"],r["staff"],r["task"],r["status"],r["note"]))
 def import_page(self):
  p=self.pages["ورود اطلاعات از Excel"];ttk.Label(p,text="ورود فایل‌های اکسل مبنا (کلوپ سفید و چک‌لیست نظارت)؛ وارد کردن مجدد ممکن است داده‌های تکراری بسازد.",font=("Segoe UI",11)).pack(anchor="e",pady=6)
  ttk.Button(p,text="انتخاب فایل اکسل و وارد کردن",command=self.import_excel).pack(anchor="e",pady=10)
  self.log=tk.Text(p,height=20,wrap="word");self.log.pack(fill="both",expand=True)
  ttk.Label(p,text="پشتیبانی: شیت‌های کلی ماهانه، جدول حسابداری ماهیانه، مقایسه فروشندگان و وظایف/خطای فروش. فرمول‌ها از مقادیر ذخیره‌شده Excel خوانده می‌شوند.",foreground="#555").pack(anchor="e")
 def import_excel(self):
  path=filedialog.askopenfilename(filetypes=[("Excel Workbook","*.xlsx *.xlsm")])
  if not path:return
  try:
   import openpyxl
   wb=openpyxl.load_workbook(path,data_only=True)
   added=0;logs=[]
   for ws in wb.worksheets:
    title=ws.title.strip()
    if title.startswith("کلی "):
     for row in ws.iter_rows(min_row=2,values_only=True):
      day=row[0]
      if not day:continue
      # Main sheets use B/C film morning/evening, D/E side morning/evening.
      for idx,cat,shift in [(1,"فیلم","صبح"),(2,"فیلم","عصر"),(3,"جانبی","صبح"),(4,"جانبی","عصر")]:
       v=row[idx] if idx<len(row) else None
       if isinstance(v,(int,float)) and v>0:
        self.db.execute("INSERT INTO sales(day,shift,category,amount,customers,staff,source) VALUES(?,?,?,?,?,?,?)",(norm_date(day),shift,cat,float(v),0,"نامشخص","Excel"));added+=1
      # Column L is expense description; daily accounting expenses are recorded separately via monthly sheet.
     logs.append(f"شیت {title}: ردیف‌های فروش روزانه بررسی شد.")
    if title=="جدول حسابداری ماهیانه":
     for row in ws.iter_rows(min_row=2,values_only=True):
      if row[0] and isinstance(row[1],(int,float)) and all(isinstance(row[i],(int,float)) for i in [2,3,6]):
       self.db.execute("INSERT INTO monthly(month,year,film,side,expenses,source) VALUES(?,?,?,?,?,?)",(str(row[0]),int(row[1]),float(row[2]),float(row[3]),float(row[6]),"Excel"));logs.append(f"گزارش ماهانه {row[0]} {int(row[1])} وارد شد.")
    if title=="مقایسه نیمه دوم مرداد":
     headers=[ws.cell(1,c).value for c in range(1,ws.max_column+1)]
     names=[str(headers[i]).strip() for i in [1,3,5] if i<len(headers) and headers[i]]
     for row in ws.iter_rows(min_row=3,values_only=True):
      day=row[0]
      if not day:continue
      for j,staff in enumerate(["آقای لشکری","آقای رفیعی","آقای ایرانمنش"]):
       film=row[1+j*2] if 1+j*2<len(row) else None;side=row[2+j*2] if 2+j*2<len(row) else None
       if isinstance(film,(int,float)) and film>0:self.db.execute("INSERT INTO sales(day,shift,category,amount,customers,staff,source) VALUES(?,?,?,?,?,?,?)",(norm_date(day),"ثبت نشده","فیلم",float(film),0,staff,"Excel"));added+=1
       if isinstance(side,(int,float)) and side>0:self.db.execute("INSERT INTO sales(day,shift,category,amount,customers,staff,source) VALUES(?,?,?,?,?,?,?)",(norm_date(day),"ثبت نشده","جانبی",float(side),0,staff,"Excel"));added+=1
     logs.append("شیت مقایسه نیمه دوم مرداد: فروش افراد به تفکیک وارد شد.")
    if title=="وظایف روزانه":
     for row in ws.iter_rows(min_row=3,max_row=7,values_only=True):
      if row[1]:
       for j,dayname in enumerate(["شنبه","یکشنبه","دوشنبه","سه‌شنبه","چهارشنبه","پنجشنبه","جمعه"],2):
        st=row[j] if j<len(row) else None
        if st in STATUS:self.db.execute("INSERT INTO checks(period,staff,day,task,status,note) VALUES(?,?,?,?,?,?)",("Excel","همگانی",dayname,str(row[1]),str(st),""));added+=1
     logs.append("وظایف روزانه چک‌لیست وارد شد.")
    if title=="وظایف هفتگی":
     for row in ws.iter_rows(min_row=3,max_row=7,values_only=True):
      if row[1] and row[2] in STATUS:self.db.execute("INSERT INTO checks(period,staff,day,task,status,note) VALUES(?,?,?,?,?,?)",("Excel","همگانی","هفتگی",str(row[1]),str(row[2]),str(row[3] or "")));added+=1
     logs.append("وظایف هفتگی چک‌لیست وارد شد.")
    if title=="وظایف اختصاصی":
     for row in ws.iter_rows(min_row=3,max_row=8,values_only=True):
      if row[0] and row[1] and row[2] in STATUS:self.db.execute("INSERT INTO checks(period,staff,day,task,status,note) VALUES(?,?,?,?,?,?)",("Excel",str(row[0]),"هفتگی",str(row[1]),str(row[2]),str(row[3] or "")));added+=1
     logs.append("وظایف اختصاصی فروشندگان وارد شد.")
    if title=="خطای فروش":
     for row in ws.iter_rows(min_row=3,max_row=4,values_only=True):
      if row[0]:self.db.execute("INSERT INTO errorstats(period,staff,total_slips,bad_slips,total_errors,error_type) VALUES(?,?,?,?,?,?)",("Excel",str(row[0]),int(row[1] or 0),int(row[2] or 0),int(row[3] or 0),str(row[5] or "")))
     logs.append("آمار خطاهای فروش وارد شد.")
   self.db.commit();self.log.delete("1.0","end");self.log.insert("end",f"ورود تمام شد؛ {added} ردیف فروش/وظیفه اضافه شد.\n"+ "\n".join(logs)+"\nتوجه: شیت‌های روزانه واردشده در فروش و ردیف‌های جدول ماهانه جدا هستند؛ برای جلوگیری از دوباره‌شماری، گزارش‌های ماهانه و روزانه را در تراز مستقل بررسی کنید.")
   self.refresh_dashboard();self.refresh_month();self.refresh_staff();self.refresh_checks();self.refresh_sales()
  except Exception as e:messagebox.showerror("خطا در Excel",str(e)+"\n"+traceback.format_exc())
 def export_page(self):
  p=self.pages["خروجی و پشتیبان"];ttk.Label(p,text="خروجی CSV از جدول‌ها برای Excel، و پشتیبان کامل پایگاه داده").pack(anchor="e",pady=10)
  for name,query,headers in [("فروش","SELECT day,shift,category,amount,customers,staff,source FROM sales",["date","shift","category","amount","customers","staff","source"]),("هزینه","SELECT day,title,amount,source FROM expenses",["date","title","amount","source"]),("نظارت","SELECT period,staff,task,status,note FROM checks",["period","staff","task","status","note"]),("ماهانه","SELECT month,year,film,side,expenses,source FROM monthly",["month","year","film","side","expenses","source"]),("خطا","SELECT period,staff,total_slips,bad_slips,total_errors,error_type FROM errorstats",["period","staff","total_slips","bad_slips","total_errors","error_type"])]:
   ttk.Button(p,text=f"خروجی CSV: {name}",command=lambda q=query,h=headers,n=name:self.export_csv(q,h,n)).pack(anchor="e",pady=4)
  ttk.Button(p,text="ذخیره پشتیبان SQLite",command=self.backup).pack(anchor="e",pady=8)
 def export_csv(self,q,headers,name):
  path=filedialog.asksaveasfilename(defaultextension=".csv",initialfile=name+".csv",filetypes=[("CSV","*.csv")])
  if not path:return
  rows=self.db.execute(q).fetchall()
  with open(path,"w",newline="",encoding="utf-8-sig") as f:
   w=csv.writer(f);w.writerow(headers);w.writerows([tuple(r) for r in rows])
  messagebox.showinfo("خروجی","فایل ذخیره شد.")
 def backup(self):
  path=filedialog.asksaveasfilename(defaultextension=".db",initialfile="oxiw_manager_backup.db",filetypes=[("SQLite DB","*.db")])
  if path:
   dest=sqlite3.connect(path);self.db.backup(dest);dest.close();messagebox.showinfo("پشتیبان","پشتیبان پایگاه داده ذخیره شد.")
if __name__=="__main__":
 root=tk.Tk();App(root);root.mainloop()
