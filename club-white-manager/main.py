import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3, hashlib, secrets, os
from datetime import date
APP_NAME="Oxiw Manager"; DB=os.path.join(os.path.dirname(os.path.abspath(__file__)),"oxiw_manager.db")
def dbopen():
 d=sqlite3.connect(DB); d.executescript('''CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY,salt TEXT,phash TEXT);CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,day TEXT,shift TEXT,category TEXT,amount INTEGER,customers INTEGER);CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY,day TEXT,title TEXT,amount INTEGER);CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY,day TEXT,staff TEXT,task TEXT,status TEXT);''');d.commit();return d
def ph(p,s):return hashlib.pbkdf2_hmac('sha256',p.encode(),s.encode(),240000).hex()
class App:
 def __init__(self,r):
  self.r=r;self.d=dbopen();r.title(APP_NAME);r.geometry('1050x700');r.minsize(850,560);self.login()
 def clear(self):
  for w in self.r.winfo_children():w.destroy()
 def login(self):
  self.clear();f=ttk.Frame(self.r,padding=35);f.place(relx=.5,rely=.5,anchor='center');ttk.Label(f,text=APP_NAME,font=('Segoe UI',24,'bold')).grid(row=0,column=0,columnspan=2,pady=10);ttk.Label(f,text='سامانه مدیریت کلوپ سفید').grid(row=1,column=0,columnspan=2,pady=8)
  ttk.Label(f,text='نام کاربری مدیر').grid(row=2,column=0);self.u=ttk.Entry(f,width=28);self.u.grid(row=2,column=1,pady=7);ttk.Label(f,text='رمز عبور (حداقل ۸ کاراکتر)').grid(row=3,column=0);self.p=ttk.Entry(f,width=28,show='*');self.p.grid(row=3,column=1,pady=7);ttk.Button(f,text='ورود / ایجاد حساب اولیه',command=self.auth).grid(row=4,column=0,columnspan=2,sticky='ew',pady=12)
 def auth(self):
  u=self.u.get().strip();p=self.p.get();row=self.d.execute('SELECT salt,phash FROM users WHERE username=?',(u,)).fetchone()
  if len(u)<3 or len(p)<8:messagebox.showerror('خطا','نام کاربری حداقل ۳ و رمز حداقل ۸ کاراکتر باشد.');return
  if row:
   if not secrets.compare_digest(ph(p,row[0]),row[1]):messagebox.showerror('خطا','ورود ناموفق');return
  else:
   if self.d.execute('SELECT COUNT(*) FROM users').fetchone()[0]:messagebox.showerror('خطا','حساب مدیر قبلاً ایجاد شده است.');return
   s=secrets.token_hex(16);self.d.execute('INSERT INTO users VALUES(?,?,?)',(u,s,ph(p,s)));self.d.commit()
  self.home()
 def home(self):
  self.clear();top=ttk.Frame(self.r,padding=12);top.pack(fill='x');ttk.Label(top,text=APP_NAME,font=('Segoe UI',20,'bold')).pack(side='right');ttk.Label(top,text='مدیریت کلوپ سفید').pack(side='right',padx=15);ttk.Button(top,text='خروج',command=self.login).pack(side='left');n=ttk.Notebook(self.r);n.pack(fill='both',expand=True,padx=12,pady=8)
  self.tabs={}
  for name in ['ثبت فروش','ثبت هزینه','داشبورد مالی','نظارت روزانه']:
   f=ttk.Frame(n,padding=12);n.add(f,text=name);self.tabs[name]=f
  self.salesform();self.expform();self.report();self.checkform()
 def form(self,tab,items):
  f=ttk.Frame(tab);f.pack(fill='x',anchor='ne');out={}
  for i,(label,opts) in enumerate(items):
   ttk.Label(f,text=label).grid(row=0,column=i,padx=4);w=ttk.Combobox(f,values=opts,state='readonly',width=16) if opts else ttk.Entry(f,width=17);w.grid(row=1,column=i,padx=4,pady=5)
   if opts:w.set(opts[0])
   elif label=='تاریخ':w.insert(0,date.today().isoformat())
   out[label]=w
  return out
 def tree(self,tab,cols):
  t=ttk.Treeview(tab,columns=cols,show='headings');
  for c in cols:t.heading(c,text=c);t.column(c,width=135,anchor='center')
  t.pack(fill='both',expand=True,pady=8);return t
 def salesform(self):
  t=self.tabs['ثبت فروش'];self.sf=self.form(t,[('تاریخ',None),('شیفت',['صبح','عصر']),('دسته‌بندی',['فیلم ایرانی','سریال ایرانی','فیلم خارجی','انیمیشن','سریال خارجی','آهنگ','جانبی موبایل','کامپیوتر','نصب و خدمات','لوازم‌التحریر','سایر']),('مبلغ تومان',None),('تعداد مشتری',None)]);ttk.Button(t,text='ثبت فروش',command=self.savesale).pack(anchor='e');self.st=self.tree(t,['تاریخ','شیفت','دسته‌بندی','مبلغ','مشتری']);self.refreshsales()
 def savesale(self):
  try:
   a=int(self.sf['مبلغ تومان'].get());c=int(self.sf['تعداد مشتری'].get() or 1);self.d.execute('INSERT INTO sales(day,shift,category,amount,customers) VALUES(?,?,?,?,?)',(self.sf['تاریخ'].get(),self.sf['شیفت'].get(),self.sf['دسته‌بندی'].get(),a,c));self.d.commit();self.refreshsales();self.refreshreport()
  except:messagebox.showerror('خطا','مبلغ، تاریخ و تعداد مشتری را بررسی کنید.')
 def refreshsales(self):
  for x in self.st.get_children():self.st.delete(x)
  for x in self.d.execute('SELECT day,shift,category,amount,customers FROM sales ORDER BY id DESC LIMIT 300'):self.st.insert('','end',values=x)
 def expform(self):
  t=self.tabs['ثبت هزینه'];self.ef=self.form(t,[('تاریخ',None),('عنوان هزینه',None),('مبلغ تومان',None)]);ttk.Button(t,text='ثبت هزینه',command=self.saveexp).pack(anchor='e');self.et=self.tree(t,['تاریخ','عنوان','مبلغ']);self.refreshexp()
 def saveexp(self):
  try:a=int(self.ef['مبلغ تومان'].get());title=self.ef['عنوان هزینه'].get().strip();self.d.execute('INSERT INTO expenses(day,title,amount) VALUES(?,?,?)',(self.ef['تاریخ'].get(),title,a));self.d.commit();self.refreshexp();self.refreshreport()
  except:messagebox.showerror('خطا','عنوان و مبلغ را بررسی کنید.')
 def refreshexp(self):
  for x in self.et.get_children():self.et.delete(x)
  for x in self.d.execute('SELECT day,title,amount FROM expenses ORDER BY id DESC LIMIT 300'):self.et.insert('','end',values=x)
 def report(self):
  t=self.tabs['داشبورد مالی'];self.summary=ttk.Label(t,font=('Segoe UI',14),justify='right');self.summary.pack(anchor='e',pady=12);self.rt=self.tree(t,['دسته‌بندی','فروش کل','تعداد مشتری','میانگین خرید']);self.refreshreport()
 def refreshreport(self):
  if not hasattr(self,'rt'):return
  s=self.d.execute('SELECT COALESCE(SUM(amount),0),COALESCE(SUM(customers),0) FROM sales').fetchone();e=self.d.execute('SELECT COALESCE(SUM(amount),0) FROM expenses').fetchone()[0];self.summary.config(text=f'فروش ثبت‌شده: {s[0]:,} تومان\nهزینه ثبت‌شده: {e:,} تومان\nفروش منهای هزینه: {s[0]-e:,} تومان\nمشتریان: {s[1]:,}\nاین شاخص سود خالص نیست؛ نرخ سود گروه‌ها و سایر هزینه‌ها هنوز لحاظ نشده است.')
  for x in self.rt.get_children():self.rt.delete(x)
  for x in self.d.execute('SELECT category,SUM(amount),SUM(customers),CASE WHEN SUM(customers)>0 THEN SUM(amount)*1.0/SUM(customers) ELSE 0 END FROM sales GROUP BY category ORDER BY SUM(amount) DESC'):self.rt.insert('','end',values=(x[0],f'{x[1]:,}',x[2],f'{x[3]:,.0f}'))
 def checkform(self):
  t=self.tabs['نظارت روزانه'];self.cf=self.form(t,[('تاریخ',None),('فروشنده',None),('وظیفه',None),('وضعیت',['انجام شد','ناقص','انجام نشد'])]);ttk.Button(t,text='ثبت نظارت',command=self.savecheck).pack(anchor='e');self.ct=self.tree(t,['تاریخ','فروشنده','وظیفه','وضعیت']);
  for x in self.d.execute('SELECT day,staff,task,status FROM checks ORDER BY id DESC LIMIT 300'):self.ct.insert('','end',values=x)
 def savecheck(self):
  staff=self.cf['فروشنده'].get().strip();task=self.cf['وظیفه'].get().strip()
  if not staff or not task:messagebox.showerror('خطا','نام فروشنده و وظیفه لازم است.');return
  x=(self.cf['تاریخ'].get(),staff,task,self.cf['وضعیت'].get());self.d.execute('INSERT INTO checks(day,staff,task,status) VALUES(?,?,?,?)',x);self.d.commit();self.ct.insert('','end',values=x)
if __name__=='__main__':root=tk.Tk();App(root);root.mainloop()
