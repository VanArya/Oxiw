# -*- coding: utf-8 -*-
"""Oxiw Manager - offline desktop manager for Club White.
   Python standard-library runtime; Windows build is provided by GitHub Actions.
"""
from __future__ import annotations
import os, sys, json, gzip, sqlite3, hashlib, hmac, secrets, shutil, zipfile, re
from collections import Counter
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Oxiw Manager"
APP_VERSION = "1.2.0"
PAGE_SIZE = 100
MAIN_GROUP = "فروش و امور مالی"
CHECK_GROUP = "نظارت و ارزیابی"
MAIN_ORDER = [
    "ریزفروش فیلم روزانه", "فیلم روزانه", "ریز فروش جانبی", "جانبی روزانه",
    "کلی آذر", "کلی آبان", "کلی مهر", "کلی شهریور", "کلی مرداد",
    "مقایسه نیمه دوم مرداد", "جدول حسابداری ماهیانه"
]
CHECK_ORDER = ["راهنمای استفاده", "وظایف روزانه", "وظایف هفتگی", "وظایف اختصاصی", "خطای فروش", "جمع‌بندی"]

BG = "#F3F6FB"
PANEL = "#FFFFFF"
NAV = "#101C31"
NAV_ACTIVE = "#1F3558"
INK = "#18263B"
MUTED = "#708097"
ACCENT = "#167D8D"
ACCENT_DARK = "#116575"
BORDER = "#E3E9F1"
GREEN = "#16845B"
RED = "#C64B4B"
UI_FONT = "Segoe UI" if os.name == "nt" else "Noto Sans Arabic UI"

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    def rtl(value):
        return get_display(arabic_reshaper.reshape(str(value))) if value is not None else ""
except Exception:
    # The Windows release workflow installs the shaping packages. This fallback
    # keeps the application usable when launched from a bare Python environment.
    def rtl(value):
        return "" if value is None else str(value)

_TkLabel = tk.Label
_TkButton = tk.Button
def RTLLabel(*args, **kwargs):
    if "text" in kwargs: kwargs["text"] = rtl(kwargs["text"])
    kwargs.setdefault("anchor", "e")
    kwargs.setdefault("justify", "right")
    return _TkLabel(*args, **kwargs)
def RTLButton(*args, **kwargs):
    if "text" in kwargs: kwargs["text"] = rtl(kwargs["text"])
    kwargs.setdefault("justify", "right")
    return _TkButton(*args, **kwargs)

# Apply proper visual direction to native message boxes as well.
for _method in ("showinfo", "showwarning", "showerror", "askyesno", "askyesnocancel"):
    _original = getattr(messagebox, _method)
    def _make_rtl(original):
        def _wrapped(title, message, *args, **kwargs):
            return original(rtl(title), rtl(message), *args, **kwargs)
        return _wrapped
    setattr(messagebox, _method, _make_rtl(_original))


def resource_path(relative: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


def user_data_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        p = Path(base) / "OxiwManager"
    else:
        p = Path.home() / ".local" / "share" / "OxiwManager"
    p.mkdir(parents=True, exist_ok=True)
    return p


def clean_num(v):
    if isinstance(v, bool):
        return "بله" if v else "خیر"
    if isinstance(v, float):
        if abs(v - round(v)) < 1e-9:
            return f"{int(round(v)):,}"
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    if isinstance(v, int):
        return f"{v:,}"
    return "" if v is None else str(v)


def col_letter(n: int) -> str:
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def col_number(ref: str) -> int:
    n = 0
    for c in ref:
        if c.isalpha():
            n = n * 26 + ord(c.upper()) - 64
        else:
            break
    return n


def excel_serial_to_jalali(value: float) -> str:
    """Convert an Excel 1900-system date serial to a Jalali date string."""
    g = datetime(1899, 12, 30) + timedelta(days=float(value))
    gy, gm, gd = g.year, g.month, g.day
    g_d_m = [0,31,59,90,120,151,181,212,243,273,304,334]
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621
    gy2 = gy + 1 if gm > 2 else gy
    days = (365 * gy + (gy2 + 3)//4 - (gy2 + 99)//100 + (gy2 + 399)//400
            - 80 + gd + g_d_m[gm-1])
    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return f"{jy:04d}.{jm:02d}.{jd:02d}"


class Store:
    def __init__(self):
        self.folder = user_data_dir()
        self.db_path = self.folder / "oxiw_manager.db"
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._schema()
        self._seed_if_empty()

    def _schema(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS sheets (
            name TEXT PRIMARY KEY, group_name TEXT NOT NULL, source_file TEXT,
            header_row INTEGER NOT NULL DEFAULT 0, sort_order INTEGER NOT NULL DEFAULT 0,
            rows_json TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT, event_time TEXT NOT NULL,
            action TEXT NOT NULL, sheet_name TEXT, details TEXT
        );
        """)
        self.conn.commit()

    def _seed_if_empty(self):
        count = self.conn.execute("SELECT COUNT(*) FROM sheets").fetchone()[0]
        if count:
            return
        seed_path = resource_path(os.path.join("data", "oxiw_seed.json.gz"))
        with gzip.open(seed_path, "rt", encoding="utf-8") as f:
            data = json.load(f)
        order = 0
        for group in data.get("groups", []):
            for sh in group.get("sheets", []):
                self.save_sheet(sh["name"], group["name"], group["source"],
                                sh.get("header_row", 0), sh.get("rows", []), order, audit=False)
                order += 1
        self.log("seed", None, "اطلاعات اولیه از دو فایل اصلی بارگذاری شد")

    def backup(self, label="backup"):
        self.conn.commit()
        try:
            self.conn.execute("PRAGMA wal_checkpoint(FULL)")
        except Exception:
            pass
        stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        target=self.folder/f"{label}_{stamp}.db"
        shutil.copy2(self.db_path,target)
        # Prevent unlimited growth when users edit many cells; keep the 30 most recent snapshots.
        backups=sorted([f for f in self.folder.glob("*.db") if f.name != self.db_path.name], key=lambda x:x.stat().st_mtime, reverse=True)
        for stale in backups[30:]:
            try: stale.unlink()
            except OSError: pass
        return target

    def list_backups(self):
        files = list(self.folder.glob("*.db"))
        return sorted([f for f in files if f.name != self.db_path.name], key=lambda x: x.stat().st_mtime, reverse=True)

    def restore_from(self, backup_path):
        source = Path(backup_path)
        if not source.is_file() or source.suffix.lower() != ".db" or source.resolve() == self.db_path.resolve():
            raise ValueError("فایل پشتیبان معتبر نیست یا همان پایگاه داده فعال انتخاب شده است.")
        # Preserve the live database before replacing it.
        self.backup("before_restore")
        self.conn.commit()
        try:
            self.conn.execute("PRAGMA wal_checkpoint(FULL)")
        except Exception:
            pass
        self.conn.close()
        shutil.copy2(source, self.db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._schema()
        self.log("restore", None, f"بازیابی از نسخه پشتیبان {source.name}")

    def log(self, action, sheet, details):
        self.conn.execute("INSERT INTO audit(event_time,action,sheet_name,details) VALUES(?,?,?,?)",
                          (datetime.now().isoformat(timespec="seconds"), action, sheet, details))
        self.conn.commit()

    def save_sheet(self, name, group, source, header_row, rows, sort_order=None, audit=True):
        if sort_order is None:
            ex = self.conn.execute("SELECT sort_order FROM sheets WHERE name=?", (name,)).fetchone()
            sort_order = ex[0] if ex else self.conn.execute("SELECT COALESCE(MAX(sort_order),-1)+1 FROM sheets").fetchone()[0]
        self.conn.execute("""INSERT INTO sheets(name,group_name,source_file,header_row,sort_order,rows_json,updated_at)
          VALUES(?,?,?,?,?,?,?) ON CONFLICT(name) DO UPDATE SET
          group_name=excluded.group_name, source_file=excluded.source_file,
          header_row=excluded.header_row, sort_order=excluded.sort_order,
          rows_json=excluded.rows_json, updated_at=excluded.updated_at""",
          (name, group, source, int(header_row), int(sort_order), json.dumps(rows, ensure_ascii=False, separators=(",", ":")), datetime.now().isoformat(timespec="seconds")))
        self.conn.commit()
        if audit:
            self.log("save", name, "تغییرات شیت ذخیره شد")

    def get_sheet(self, name):
        row = self.conn.execute("SELECT name,group_name,source_file,header_row,sort_order,rows_json FROM sheets WHERE name=?", (name,)).fetchone()
        if not row:
            return None
        return {"name":row[0], "group":row[1], "source":row[2], "header_row":row[3], "order":row[4], "rows":json.loads(row[5])}

    def all_sheets(self):
        result = []
        for row in self.conn.execute("SELECT name,group_name,source_file,header_row,sort_order,rows_json FROM sheets ORDER BY sort_order,name"):
            result.append({"name":row[0], "group":row[1], "source":row[2], "header_row":row[3], "order":row[4], "rows":json.loads(row[5])})
        return result

    def groups(self):
        out = {}
        for sh in self.all_sheets():
            out.setdefault(sh["group"], []).append(sh["name"])
        # Keep the workbook order and the workbook section order.
        return out

    def setting(self, key):
        r = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else None

    def set_setting(self, key, value):
        self.conn.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key,value))
        self.conn.commit()

    def import_sheets(self, imported, mode):
        """mode=replace | merge. Import only matching workbook sheets plus new sheets."""
        known = {s["name"]:s for s in self.all_sheets()}
        matched = 0
        added = 0
        inserted_rows = 0
        for name, incoming in imported.items():
            existing = known.get(name)
            if existing:
                matched += 1
                if mode == "replace":
                    self.save_sheet(name, existing["group"], incoming.get("source", existing["source"]),
                                    incoming.get("header_row", existing["header_row"]), incoming["rows"], existing["order"], audit=False)
                    inserted_rows += max(0, len(incoming["rows"]) - existing["header_row"] - 1)
                else:
                    current = existing["rows"]
                    h = existing["header_row"]
                    existing_counts = Counter(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in current[h+1:])
                    incoming_counts = Counter()
                    new_rows = []
                    for r in incoming["rows"][incoming.get("header_row",h)+1:]:
                        key = json.dumps(r, ensure_ascii=False, sort_keys=True)
                        incoming_counts[key] += 1
                        # Multiset comparison preserves legitimate repeated transactions.
                        if incoming_counts[key] > existing_counts[key]:
                            new_rows.append(r)
                    merged = current + new_rows
                    self.save_sheet(name, existing["group"], incoming.get("source", existing["source"]), h, merged, existing["order"], audit=False)
                    inserted_rows += len(new_rows)
            else:
                group = incoming.get("group") or "واردشده از اکسل"
                order = self.conn.execute("SELECT COALESCE(MAX(sort_order),-1)+1 FROM sheets").fetchone()[0]
                self.save_sheet(name, group, incoming.get("source"), incoming.get("header_row",0), incoming["rows"], order, audit=False)
                added += 1
                inserted_rows += max(0, len(incoming["rows"]) - incoming.get("header_row",0) - 1)
        self.log("import", None, f"شیت هم‌نام: {matched}، شیت جدید: {added}، ردیف واردشده: {inserted_rows}، روش: {mode}")
        return matched, added, inserted_rows


# ---------- XLSX reader: standard-library implementation ----------
NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def read_xlsx(path: str, expected_header_rows=None) -> dict:
    """Read all visible values from a normal .xlsx workbook without Excel/Office.
       Formula cells use their saved cached values. All cell references are preserved.
    """
    expected_header_rows = dict(expected_header_rows or {})
    # The comparative workbook has a title row above its column headers.
    # Keep this layout explicit so importing the original workbook cannot
    # accidentally treat the header as an extra transaction during merge.
    expected_header_rows.setdefault("مقایسه نیمه دوم مرداد", 1)
    with zipfile.ZipFile(path, "r") as z:
        names = set(z.namelist())
        if "xl/workbook.xml" not in names:
            raise ValueError("ساختار فایل معتبر XLSX نیست یا فایل خراب است.")
        workbook_root = ET.fromstring(z.read("xl/workbook.xml"))
        rel_root = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rels = {r.attrib["Id"]:r.attrib["Target"] for r in rel_root if r.attrib.get("Id")}
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root:
                shared.append("".join(t.text or "" for t in si.iter() if _local(t.tag)=="t"))
        result = {}
        sheets_node = next((x for x in workbook_root if _local(x.tag)=="sheets"), None)
        if sheets_node is None:
            raise ValueError("هیچ شیتی در فایل پیدا نشد.")
        for sn in sheets_node:
            if _local(sn.tag) != "sheet":
                continue
            title = sn.attrib.get("name", "Sheet")
            rel_id = sn.attrib.get("{%s}id" % NS_REL)
            target = rels.get(rel_id)
            if not target:
                continue
            if target.startswith("/"):
                sheet_path = target.lstrip("/")
            else:
                sheet_path = os.path.normpath(os.path.join("xl", target)).replace("\\", "/")
            if sheet_path not in names:
                continue
            root = ET.fromstring(z.read(sheet_path))
            data_node = next((x for x in root if _local(x.tag)=="sheetData"), None)
            if data_node is None:
                result[title] = {"rows":[], "header_row":expected_header_rows.get(title,0), "source":os.path.basename(path)}
                continue
            row_map = {}
            max_row = 0
            max_col = 0
            for row_el in data_node:
                if _local(row_el.tag) != "row":
                    continue
                rnum = int(row_el.attrib.get("r", "0"))
                if rnum < 1:
                    continue
                max_row = max(max_row, rnum)
                vals = row_map.setdefault(rnum, {})
                for cell in row_el:
                    if _local(cell.tag) != "c":
                        continue
                    ref = cell.attrib.get("r", "A1")
                    cnum = col_number(ref)
                    typ = cell.attrib.get("t")
                    v_el = next((x for x in cell if _local(x.tag)=="v"), None)
                    if typ == "inlineStr":
                        value = "".join(t.text or "" for t in cell.iter() if _local(t.tag)=="t")
                    elif v_el is None or v_el.text is None:
                        value = None
                    elif typ == "s":
                        try: value = shared[int(v_el.text)]
                        except Exception: value = ""
                    elif typ == "b":
                        value = v_el.text == "1"
                    elif typ == "e":
                        value = v_el.text
                    else:
                        raw = v_el.text
                        try:
                            n = float(raw)
                            value = int(n) if n.is_integer() else n
                        except Exception:
                            value = raw
                    if value is not None and value != "":
                        vals[cnum] = value
                        max_col = max(max_col, cnum)
            rows = []
            for r in range(1, max_row+1):
                row = row_map.get(r, {})
                rows.append([row.get(c) for c in range(1, max_col+1)])
            while rows and not any(x is not None for x in rows[-1]):
                rows.pop()
            header_row = expected_header_rows.get(title)
            if header_row is None:
                # Workbooks like the checklists and comparative report have a title/group row first.
                first = rows[0] if rows else []
                second = rows[1] if len(rows)>1 else []
                header_row = 1 if (len([x for x in first if x is not None]) <= 3 and any(isinstance(x,str) and ("وظیفه" in x or "تاریخ" in x or "ردیف" in x or "نام فروشنده" in x or "شاخص" in x or "موضوع" in x) for x in second)) else 0
            # Keep numeric Excel date serials intact in storage; the table renderer
            # presents them as MM/DD to match the source workbook's date format.
            result[title] = {"rows":rows, "header_row":int(header_row), "source":os.path.basename(path)}
    if not result:
        raise ValueError("هیچ شیت قابل‌خواندنی در فایل پیدا نشد.")
    repair_known_formula_errors(result)
    return result


def repair_known_formula_errors(imported: dict):
    """Repair formulas that Excel cached as errors in the supplied workbook."""
    for name, item in imported.items():
        rows = item.get("rows", [])
        if name.startswith("کلی ") and rows:
            hdr = item.get("header_row",0)
            for r in rows[hdr+1:]:
                if len(r) > 8:
                    if r[7] == "#NAME?":
                        r[7] = (r[3] if isinstance(r[3], (int,float)) else 0) + (r[4] if isinstance(r[4], (int,float)) else 0)
                    if r[8] == "#NAME?":
                        r[8] = (r[1] if isinstance(r[1], (int,float)) else 0) + (r[2] if isinstance(r[2], (int,float)) else 0)
        if name == "جانبی روزانه" and rows:
            hdr=item.get("header_row",0)
            for r in rows[hdr+1:]:
                if len(r)>4 and r[4] == "#DIV/0!":
                    sales = r[2] if len(r)>2 and isinstance(r[2],(int,float)) else 0
                    cnt = r[3] if len(r)>3 and isinstance(r[3],(int,float)) else 0
                    r[4] = sales/cnt if cnt else None


def _write_xlsx_flat(path: str, sheets: list[dict]):
    """Write a clean .xlsx from current app data, with the same sheet names/order."""
    def esc(s):
        return (str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
                .replace('"',"&quot;").replace("'","&apos;"))
    content_types = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
      '<Default Extension="xml" ContentType="application/xml"/>',
      '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
      '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    workbook_sheets=[]
    with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
        for idx, sh in enumerate(sheets,1):
            name = sh["name"][:31]
            workbook_sheets.append(f'<sheet name="{esc(name)}" sheetId="{idx}" r:id="rId{idx}"/>')
            rels.append(f'<Relationship Id="rId{idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{idx}.xml"/>')
            content_types.append(f'<Override PartName="/xl/worksheets/sheet{idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
            rows_xml=[]
            for ri,row in enumerate(sh.get("rows",[]),1):
                cells=[]
                for ci,value in enumerate(row,1):
                    if value is None or value == "":
                        continue
                    ref=f"{col_letter(ci)}{ri}"
                    if isinstance(value,bool):
                        cells.append(f'<c r="{ref}" t="b"><v>{1 if value else 0}</v></c>')
                    elif isinstance(value,(int,float)):
                        cells.append(f'<c r="{ref}"><v>{value}</v></c>')
                    else:
                        cells.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{esc(value)}</t></is></c>')
                rows_xml.append(f'<row r="{ri}">' + "".join(cells) + '</row>')
            sheet_xml=('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
              '<sheetData>' + "".join(rows_xml) + '</sheetData></worksheet>')
            z.writestr(f"xl/worksheets/sheet{idx}.xml",sheet_xml)
        rels.append('</Relationships>')
        content_types.append('</Types>')
        workbook_xml=('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
          + "".join(workbook_sheets) + '</sheets></workbook>')
        z.writestr("[Content_Types].xml","".join(content_types))
        z.writestr("xl/workbook.xml",workbook_xml)
        z.writestr("xl/_rels/workbook.xml.rels","".join(rels))
        z.writestr("xl/styles.xml",'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="1"><font><sz val="10"/><name val="Calibri"/></font></fonts><fills count="1"><fill><patternFill patternType="none"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="1"><xf xfId="0"/></cellXfs></styleSheet>')
        z.writestr("_rels/.rels",'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')


# ---------- Template-preserving Excel exporter ----------
# The two source workbooks include meaningful Excel formats, tables, formulas,
# comments and charts. This exporter keeps those OOXML parts rather than
# rebuilding a visually empty workbook from values alone.
NS_CT = "http://schemas.openxmlformats.org/package/2006/content-types"
NS_OFFREL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_DOCREL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_SHEET = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
ET.register_namespace("", NS_SHEET)
ET.register_namespace("r", NS_OFFREL)
ET.register_namespace("ct", NS_CT)
ET.register_namespace("rel", NS_RELS)


def _tag(ns, name):
    return f"{{{ns}}}{name}"


def _read_ooxml_workbook(zf):
    root = ET.fromstring(zf.read("xl/workbook.xml"))
    relroot = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    relmap = {r.attrib.get("Id"): r.attrib.get("Target") for r in relroot}
    sheet_node = root.find(_tag(NS_SHEET, "sheets"))
    mapping = []
    for node in list(sheet_node) if sheet_node is not None else []:
        rid = node.attrib.get(_tag(NS_OFFREL, "id"))
        target = relmap.get(rid)
        if not target:
            continue
        if target.startswith("/"):
            path = target.lstrip("/")
        else:
            path = os.path.normpath(os.path.join("xl", target)).replace("\\", "/")
        mapping.append((node.attrib.get("name", "Sheet"), path, rid))
    return root, relroot, mapping


def _append_style_set(base_styles, incoming_styles):
    """Append style records from a secondary workbook and return old->new maps."""
    base_ns = base_styles.tag.split("}")[0] + "}"
    collection_names = ("numFmts", "fonts", "fills", "borders", "cellStyleXfs", "cellXfs", "cellStyles", "dxfs", "tableStyles", "colors")
    base_nodes = {e.tag.split("}")[-1]: e for e in list(base_styles)}
    incoming_nodes = {e.tag.split("}")[-1]: e for e in list(incoming_styles)}
    maps = {}
    for name in collection_names:
        src = incoming_nodes.get(name)
        if src is None:
            maps[name] = {}
            continue
        dst = base_nodes.get(name)
        if dst is None:
            dst = ET.Element(base_ns + name)
            base_styles.append(dst)
            base_nodes[name] = dst
        maps[name] = {}
        if name == "numFmts":
            used = [int(x.attrib.get("numFmtId", "163")) for x in dst]
            next_id = max([163] + used) + 1
            for i, item in enumerate(list(src)):
                old = int(item.attrib.get("numFmtId", "0"))
                new = next_id
                next_id += 1
                maps[name][old] = new
                cp = ET.fromstring(ET.tostring(item, encoding="utf-8"))
                cp.set("numFmtId", str(new))
                dst.append(cp)
        elif name in ("fonts", "fills", "borders", "cellStyleXfs", "cellXfs", "cellStyles", "dxfs", "tableStyles"):
            offset = len(dst)
            for i, item in enumerate(list(src)):
                cp = ET.fromstring(ET.tostring(item, encoding="utf-8"))
                maps[name][i] = offset + i
                if name in ("cellStyleXfs", "cellXfs"):
                    for attr, key in (("fontId", "fonts"), ("fillId", "fills"), ("borderId", "borders"), ("xfId", "cellStyleXfs")):
                        if attr in cp.attrib and key in maps and maps[key]:
                            old = int(cp.attrib[attr])
                            cp.set(attr, str(maps[key].get(old, old)))
                    if "numFmtId" in cp.attrib:
                        old = int(cp.attrib["numFmtId"])
                        if old in maps.get("numFmts", {}):
                            cp.set("numFmtId", str(maps["numFmts"][old]))
                elif name == "cellStyles" and "xfId" in cp.attrib and maps.get("cellStyleXfs"):
                    old = int(cp.attrib["xfId"])
                    cp.set("xfId", str(maps["cellStyleXfs"].get(old, old)))
                dst.append(cp)
        elif name == "colors":
            # A workbook has one indexed color palette. Keep the source palette
            # if the main workbook does not define one.
            if len(dst) == 0:
                for item in list(src):
                    dst.append(ET.fromstring(ET.tostring(item, encoding="utf-8")))
        if name not in ("colors",):
            dst.set("count", str(len(dst)))
    return maps


def _excel_col_number(cell_ref):
    return col_number(cell_ref)


def _format_cell_value(cell, value):
    """Replace a cell's value without discarding its style attribute."""
    for child in list(cell):
        if child.tag in (_tag(NS_SHEET, "v"), _tag(NS_SHEET, "f"), _tag(NS_SHEET, "is")):
            cell.remove(child)
    cell.attrib.pop("t", None)
    if value is None or value == "":
        return
    if isinstance(value, bool):
        cell.set("t", "b")
        v = ET.SubElement(cell, _tag(NS_SHEET, "v")); v.text = "1" if value else "0"
    elif isinstance(value, (int, float)):
        v = ET.SubElement(cell, _tag(NS_SHEET, "v")); v.text = str(value)
    else:
        cell.set("t", "inlineStr")
        is_node = ET.SubElement(cell, _tag(NS_SHEET, "is"))
        t_node = ET.SubElement(is_node, _tag(NS_SHEET, "t"))
        t_node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t_node.text = str(value)


def _patch_sheet_xml(xml_bytes, sheet, source_rows):
    root = ET.fromstring(xml_bytes)
    data = root.find(_tag(NS_SHEET, "sheetData"))
    if data is None:
        data = ET.SubElement(root, _tag(NS_SHEET, "sheetData"))
    db_rows = sheet.get("rows", [])
    original_len = len(source_rows or [])
    existing_rows = {int(e.attrib.get("r", "0")): e for e in list(data) if e.tag == _tag(NS_SHEET, "row")}
    # Match the current database rows by their sheet row index. Existing cell
    # nodes are reused so cell styles and formula metadata stay attached.
    max_rows = max(len(db_rows), original_len)
    for row_num in range(1, max_rows + 1):
        idx = row_num - 1
        if idx >= len(db_rows):
            row_el = existing_rows.get(row_num)
            if row_el is not None:
                data.remove(row_el)
            continue
        values = db_rows[idx] or []
        row_el = existing_rows.get(row_num)
        if row_el is None:
            # New rows inherit row/cell formatting from the last available row.
            template_row = existing_rows.get(max(existing_rows.keys(), default=0))
            if template_row is not None:
                row_el = ET.fromstring(ET.tostring(template_row, encoding="utf-8"))
                row_el.set("r", str(row_num))
                for c in row_el.findall(_tag(NS_SHEET, "c")):
                    ref = c.attrib.get("r", "A1")
                    letters = "".join(ch for ch in ref if ch.isalpha())
                    c.set("r", f"{letters}{row_num}")
                    # Translate ordinary A1 formula row references when copying.
                    f = c.find(_tag(NS_SHEET, "f"))
                    if f is not None:
                        try:
                            prev = row_num - 1
                            f.text = re.sub(r"(?<![A-Z0-9_])\$?([A-Z]{1,3})\$?" + str(prev) + r"(?!\d)", lambda m: m.group(1) + str(row_num), f.text or "")
                        except Exception:
                            pass
                data.append(row_el)
            else:
                row_el = ET.Element(_tag(NS_SHEET, "row"), {"r": str(row_num)})
                data.append(row_el)
        cell_map = {}
        for c in row_el.findall(_tag(NS_SHEET, "c")):
            ref = c.attrib.get("r", "")
            letters = "".join(ch for ch in ref if ch.isalpha())
            if letters:
                cell_map[_excel_col_number(letters)] = c
        template_values = source_rows[idx] if idx < len(source_rows or []) else []
        width = max(len(values), len(template_values or []), max(cell_map.keys(), default=0))
        for col in range(1, width + 1):
            value = values[col-1] if col <= len(values) else None
            baseline = template_values[col-1] if col <= len(template_values or []) else None
            cell = cell_map.get(col)
            if cell is None and (value is None or value == ""):
                continue
            if cell is None:
                cell = ET.Element(_tag(NS_SHEET, "c"), {"r": f"{col_letter(col)}{row_num}"})
                row_el.append(cell)
                cell_map[col] = cell
            cached_v = cell.find(_tag(NS_SHEET, "v"))
            formula_node = cell.find(_tag(NS_SHEET, "f"))
            # Google Sheets FILTER formulas in the source were exported by Excel
            # as unsupported DUMMYFUNCTION wrappers. Their cached results equal
            # the adjacent component sums, so replace them with native Excel
            # formulas and refresh the cache from the current database values.
            if (sheet.get("name") == "کلی آذر" and col in (8, 9)
                    and formula_node is not None
                    and "__xludf" in (formula_node.text or "")):
                left_col, right_col = ((4, 5) if col == 8 else (2, 3))
                left_val = values[left_col - 1] if len(values) >= left_col else 0
                right_val = values[right_col - 1] if len(values) >= right_col else 0
                total = (left_val if isinstance(left_val, (int, float)) else 0) + (right_val if isinstance(right_val, (int, float)) else 0)
                formula_node.text = f"{col_letter(left_col)}{row_num}+{col_letter(right_col)}{row_num}"
                if cached_v is None:
                    cached_v = ET.SubElement(cell, _tag(NS_SHEET, "v"))
                cached_v.text = str(total)
                cell.attrib.pop("t", None)
                continue
            if idx >= len(source_rows or []) and formula_node is not None and cached_v is not None:
                # A cloned formula row must not reuse the previous row's cached result.
                cell.remove(cached_v)
                cached_v = None
            is_formula_error = cell.attrib.get("t") == "e" and cached_v is not None and (cached_v.text or "").startswith("#")
            # Formula errors found in the old source are replaced with explicit
            # formulas for the known daily/monthly calculated columns.
            if is_formula_error:
                f = cell.find(_tag(NS_SHEET, "f"))
                if sheet["name"].startswith("کلی ") and col in (8, 9):
                    if f is None: f = ET.SubElement(cell, _tag(NS_SHEET, "f"))
                    f.text = f"D{row_num}+E{row_num}" if col == 8 else f"B{row_num}+C{row_num}"
                    if cached_v is not None: cell.remove(cached_v)
                    cell.attrib.pop("t", None)
                    continue
                if sheet["name"] == "جانبی روزانه" and col == 5:
                    if f is None: f = ET.SubElement(cell, _tag(NS_SHEET, "f"))
                    f.text = f'IF(D{row_num}=0,"",C{row_num}/D{row_num})'
                    if cached_v is not None: cell.remove(cached_v)
                    cell.attrib.pop("t", None)
                    continue
            if value == baseline and not is_formula_error:
                continue
            _format_cell_value(cell, value)
    # Keep sheet dimensions aligned with actual data extent.
    max_col = max((len(r or []) for r in db_rows), default=1)
    max_row = max(1, len(db_rows))
    dim = root.find(_tag(NS_SHEET, "dimension"))
    if dim is not None:
        dim.set("ref", f"A1:{col_letter(max_col)}{max_row}")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _style_patch_for_secondary_sheet(xml_bytes, style_offset, dxf_offset, style_maps):
    root = ET.fromstring(xml_bytes)
    for cell in root.iter(_tag(NS_SHEET, "c")):
        old = int(cell.attrib.get("s", "0"))
        # All default-style cells from the secondary file must point to the
        # secondary workbook's own default style, not the primary workbook's.
        cell.set("s", str(style_offset + old))
    for node in root.iter():
        if "dxfId" in node.attrib:
            node.set("dxfId", str(dxf_offset + int(node.attrib["dxfId"])))
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _sheet_table_targets(zf, worksheet_path):
    relpath = os.path.join(os.path.dirname(worksheet_path), "_rels", os.path.basename(worksheet_path) + ".rels").replace("\\", "/")
    if relpath not in zf.namelist():
        return []
    root = ET.fromstring(zf.read(relpath))
    out = []
    for rel in root:
        if rel.attrib.get("Type", "").endswith("/table"):
            target = rel.attrib.get("Target", "")
            part = os.path.normpath(os.path.join(os.path.dirname(worksheet_path), target)).replace("\\", "/")
            out.append(part)
    return out


def _update_table_range(xml_bytes, old_last_row, new_last_row):
    root = ET.fromstring(xml_bytes)
    for node in root.iter():
        if "ref" in node.attrib:
            ref = node.attrib["ref"]
            match = re.fullmatch(r"(\$?[A-Z]{1,3}\$?\d+):(\$?[A-Z]{1,3}\$?)(\d+)", ref)
            if match and int(match.group(3)) == old_last_row:
                node.set("ref", f"{match.group(1)}:{match.group(2)}{new_last_row}")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def write_xlsx(path: str, sheets: list[dict]):
    """Export a combined 17-sheet workbook while retaining source styles/charts/formulas."""
    data_dir = Path(resource_path("data"))
    main_template = data_dir / "ClubWhite_Main_Source.xlsx"
    check_template = data_dir / "ClubWhite_Checklist_Source.xlsx"
    if not main_template.exists() or not check_template.exists():
        return _write_xlsx_flat(path, sheets)

    by_name = {s["name"]: s for s in sheets}
    temp_main = read_xlsx(str(main_template))
    temp_check = read_xlsx(str(check_template))

    with zipfile.ZipFile(main_template, "r") as main_zip, zipfile.ZipFile(check_template, "r") as check_zip:
        main_wb, main_rels, main_mapping = _read_ooxml_workbook(main_zip)
        check_wb, check_rels, check_mapping = _read_ooxml_workbook(check_zip)
        main_styles = ET.fromstring(main_zip.read("xl/styles.xml"))
        check_styles = ET.fromstring(check_zip.read("xl/styles.xml"))
        main_cell_xfs = main_styles.find(_tag(NS_SHEET, "cellXfs"))
        main_dxf_node = main_styles.find(_tag(NS_SHEET, "dxfs"))
        style_offset = len(main_cell_xfs) if main_cell_xfs is not None else 0
        dxf_offset = len(main_dxf_node) if main_dxf_node is not None else 0
        style_maps = _append_style_set(main_styles, check_styles)

        # Append the six checklist sheets and their workbook relationships.
        sheets_node = main_wb.find(_tag(NS_SHEET, "sheets"))
        used_rids = [int(re.sub(r"\D", "", r.attrib.get("Id", "0")) or 0) for r in main_rels]
        next_rid = max(used_rids, default=0) + 1
        next_sheet_id = max([int(sh_node.attrib.get("sheetId", "0")) for sh_node in (list(sheets_node) if sheets_node is not None else [])] or [0]) + 1
        appended_mapping = []
        for i, (name, old_path, _old_rid) in enumerate(check_mapping):
            new_path = f"xl/worksheets/sheet{next_sheet_id}.xml"
            rid = f"rId{next_rid}"
            ET.SubElement(sheets_node, _tag(NS_SHEET, "sheet"), {"name": name[:31], "sheetId": str(next_sheet_id), _tag(NS_OFFREL, "id"): rid})
            ET.SubElement(main_rels, _tag(NS_RELS, "Relationship"), {"Id": rid, "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet", "Target": f"worksheets/sheet{next_sheet_id}.xml"})
            appended_mapping.append((name, old_path, new_path))
            next_rid += 1; next_sheet_id += 1

        calc = main_wb.find(_tag(NS_SHEET, "calcPr"))
        if calc is None:
            calc = ET.SubElement(main_wb, _tag(NS_SHEET, "calcPr"))
        calc.set("calcMode", "auto"); calc.set("fullCalcOnLoad", "1"); calc.set("forceFullCalc", "1")

        content_types = ET.fromstring(main_zip.read("[Content_Types].xml"))
        existing_ct = {e.attrib.get("PartName") for e in content_types}
        for _name, _old, new_path in appended_mapping:
            part_name = "/" + new_path
            if part_name not in existing_ct:
                ET.SubElement(content_types, _tag(NS_CT, "Override"), {"PartName": part_name, "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"})

        output_parts = {name: main_zip.read(name) for name in main_zip.namelist()}
        # Patch finance sheets in-place while preserving the Excel-authored XML.
        for name, old_path, _rid in main_mapping:
            sh = by_name.get(name)
            if not sh: continue
            baseline = temp_main.get(name, {}).get("rows", [])
            output_parts[old_path] = _patch_sheet_xml(main_zip.read(old_path), sh, baseline)
            old_last = len(baseline); new_last = len(sh.get("rows", []))
            if new_last != old_last:
                for table_path in _sheet_table_targets(main_zip, old_path):
                    if table_path in output_parts:
                        output_parts[table_path] = _update_table_range(output_parts[table_path], old_last, new_last)
        # Add checklist sheets with style IDs mapped into the combined style table.
        for name, old_path, new_path in appended_mapping:
            sh = by_name.get(name)
            source_xml = check_zip.read(old_path)
            if sh:
                baseline = temp_check.get(name, {}).get("rows", [])
                source_xml = _patch_sheet_xml(source_xml, sh, baseline)
            source_xml = _style_patch_for_secondary_sheet(source_xml, style_offset, dxf_offset, style_maps)
            output_parts[new_path] = source_xml

        # Sheets imported later from a third workbook are appended too, with a
        # clean default grid rather than silently disappearing on export.
        template_names = {n for n, _p, _r in main_mapping} | {n for n, _p, _r in check_mapping}
        extras = [sh for sh in sheets if sh["name"] not in template_names]
        for sh in extras:
            sid = next_sheet_id
            rid = f"rId{next_rid}"
            name = sh["name"][:31]
            ET.SubElement(sheets_node, _tag(NS_SHEET, "sheet"), {"name": name, "sheetId": str(sid), _tag(NS_OFFREL, "id"): rid})
            ET.SubElement(main_rels, _tag(NS_RELS, "Relationship"), {"Id": rid, "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet", "Target": f"worksheets/sheet{sid}.xml"})
            rows_xml=[]
            for ri, row in enumerate(sh.get("rows", []), 1):
                cells=[]
                for ci, value in enumerate(row or [], 1):
                    if value is None or value == "": continue
                    ref=f"{col_letter(ci)}{ri}"
                    if isinstance(value, bool): cells.append(f'<c r="{ref}" t="b"><v>{1 if value else 0}</v></c>')
                    elif isinstance(value, (int,float)): cells.append(f'<c r="{ref}"><v>{value}</v></c>')
                    else: cells.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{str(value).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")}</t></is></c>')
                rows_xml.append(f'<row r="{ri}">' + "".join(cells) + '</row>')
            sheet_xml=('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
              + "".join(rows_xml) + '</sheetData></worksheet>')
            output_parts[f"xl/worksheets/sheet{sid}.xml"] = sheet_xml.encode("utf-8")
            ET.SubElement(content_types, _tag(NS_CT, "Override"), {"PartName": f"/xl/worksheets/sheet{sid}.xml", "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"})
            next_rid += 1; next_sheet_id += 1

        output_parts["xl/styles.xml"] = ET.tostring(main_styles, encoding="utf-8", xml_declaration=True)
        output_parts["xl/workbook.xml"] = ET.tostring(main_wb, encoding="utf-8", xml_declaration=True)
        output_parts["xl/_rels/workbook.xml.rels"] = ET.tostring(main_rels, encoding="utf-8", xml_declaration=True)
        output_parts["[Content_Types].xml"] = ET.tostring(content_types, encoding="utf-8", xml_declaration=True)

        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
            for name, raw in output_parts.items():
                out.writestr(name, raw)


# ---------- Authentication ----------
def password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240000)
    return "pbkdf2_sha256$240000$" + salt.hex() + "$" + digest.hex()


def verify_password(password: str, encoded: str) -> bool:
    try:
        algo, rounds, salt_hex, hash_hex = encoded.split("$")
        if algo != "pbkdf2_sha256": return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(rounds))
        return hmac.compare_digest(digest.hex(), hash_hex)
    except Exception:
        return False


def authenticate(root: tk.Tk, store: Store) -> bool:
    existing = store.setting("password_hash")
    win = tk.Toplevel(root)
    win.title("ورود امن | Oxiw Manager")
    win.configure(bg=BG)
    win.resizable(False, False)
    win.transient(root)
    win.grab_set()
    win.geometry("430x360" if not existing else "430x300")
    ok = {"value":False}
    box = tk.Frame(win,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
    box.pack(fill="both",expand=True,padx=24,pady=24)
    RTLLabel(box,text="OXIW",font=(UI_FONT,22,"bold"),fg=ACCENT,bg=PANEL).pack(pady=(22,2))
    RTLLabel(box,text="مدیریت کلوپ سفید",font=(UI_FONT,14,"bold"),fg=INK,bg=PANEL).pack()
    RTLLabel(box,text="برای دسترسی به اطلاعات مالی رمز عبور را وارد کنید" if existing else "برای اولین اجرا یک رمز عبور اختصاصی بسازید",font=(UI_FONT,9),fg=MUTED,bg=PANEL).pack(pady=(8,18))
    RTLLabel(box,text="رمز عبور",anchor="e",font=(UI_FONT,9,"bold"),fg=INK,bg=PANEL).pack(fill="x",padx=35)
    first = tk.Entry(box,show="●",font=(UI_FONT,12),justify="center",relief="solid",bd=1)
    first.pack(fill="x",padx=35,pady=(5,12),ipady=7)
    second=None
    if not existing:
        RTLLabel(box,text="تکرار رمز عبور",anchor="e",font=(UI_FONT,9,"bold"),fg=INK,bg=PANEL).pack(fill="x",padx=35)
        second=tk.Entry(box,show="●",font=(UI_FONT,12),justify="center",relief="solid",bd=1)
        second.pack(fill="x",padx=35,pady=(5,10),ipady=7)
    hint=RTLLabel(box,text="حداقل ۸ نویسه",font=(UI_FONT,8),fg=MUTED,bg=PANEL)
    if not existing: hint.pack()
    def submit(event=None):
        pwd=first.get()
        if not existing:
            if len(pwd)<8:
                messagebox.showwarning("رمز عبور","رمز باید حداقل ۸ نویسه داشته باشد.",parent=win); return
            if pwd != second.get():
                messagebox.showwarning("رمز عبور","تکرار رمز با رمز اصلی یکسان نیست.",parent=win); return
            store.set_setting("password_hash",password_hash(pwd))
        elif not verify_password(pwd,existing):
            messagebox.showerror("ورود ناموفق","رمز عبور صحیح نیست.",parent=win); first.delete(0,"end"); first.focus_set(); return
        ok["value"]=True; win.destroy()
    btn=RTLButton(box,text="ایجاد رمز و ورود" if not existing else "ورود به برنامه",command=submit,bg=ACCENT,fg="white",activebackground=ACCENT_DARK,activeforeground="white",font=(UI_FONT,10,"bold"),bd=0,cursor="hand2")
    btn.pack(fill="x",padx=35,pady=(15,18),ipady=9)
    first.bind("<Return>",submit)
    if second: second.bind("<Return>",submit)
    win.protocol("WM_DELETE_WINDOW",lambda:win.destroy())
    first.focus_set(); root.wait_window(win)
    return ok["value"]


class OxiwApp:
    def __init__(self, root: tk.Tk, store: Store):
        self.root=root; self.store=store
        self.root.title(rtl(f"{APP_NAME} | کلوپ سفید | نسخه {APP_VERSION}"))
        self.root.geometry("1440x900")
        self.root.minsize(1100,700)
        self.root.configure(bg=BG)
        try: self.root.tk.call("tk", "scaling", 1.15)
        except Exception: pass
        self.current_sheet=None
        self.current_page=0
        self.filtered_indices=[]
        self.sort_column=None
        self.sort_reverse=False
        self.search_var=tk.StringVar()
        self.search_trace_id=None
        self._style()
        self._layout()
        self.show_dashboard()

    def _style(self):
        style=ttk.Style()
        try: style.theme_use("clam")
        except Exception: pass
        style.configure("Treeview",background="#FFFFFF",foreground=INK,fieldbackground="#FFFFFF",font=(UI_FONT,9),rowheight=30,borderwidth=0)
        style.configure("Treeview.Heading",background="#EAF0F6",foreground="#24364E",font=(UI_FONT,9,"bold"),relief="flat",padding=(8,9))
        style.map("Treeview",background=[("selected",ACCENT)],foreground=[("selected","#FFFFFF")])
        style.configure("TScrollbar",background="#EDF1F6",troughcolor="#F6F8FB",arrowcolor=MUTED)
        style.configure("TCombobox",padding=5)

    def _layout(self):
        self.root.grid_columnconfigure(0,weight=1)
        self.root.grid_columnconfigure(1,minsize=285)
        self.root.grid_rowconfigure(0,weight=1)
        self.content=tk.Frame(self.root,bg=BG)
        self.content.grid(row=0,column=0,sticky="nsew")
        self.content.grid_columnconfigure(0,weight=1)
        self.content.grid_rowconfigure(1,weight=1)
        self.header=tk.Frame(self.content,bg=PANEL,height=76,highlightbackground=BORDER,highlightthickness=1)
        self.header.grid(row=0,column=0,sticky="ew",padx=(18,0),pady=(18,12))
        self.header.grid_columnconfigure(0,weight=1)
        self.page_title=RTLLabel(self.header,text="داشبورد مدیریتی",font=(UI_FONT,16,"bold"),fg=INK,bg=PANEL,anchor="e")
        self.page_title.grid(row=0,column=0,sticky="e",padx=22,pady=(13,0))
        self.page_subtitle=RTLLabel(self.header,text="نمای کلی اطلاعات ثبت‌شده کلوپ سفید",font=(UI_FONT,9),fg=MUTED,bg=PANEL,anchor="e")
        self.page_subtitle.grid(row=1,column=0,sticky="e",padx=22,pady=(1,13))
        self.header_actions=tk.Frame(self.header,bg=PANEL)
        self.header_actions.grid(row=0,column=1,rowspan=2,sticky="e",padx=16)
        self.body=tk.Frame(self.content,bg=BG)
        self.body.grid(row=1,column=0,sticky="nsew",padx=(18,0),pady=(0,18))
        self.body.grid_columnconfigure(0,weight=1); self.body.grid_rowconfigure(0,weight=1)
        self.sidebar=tk.Frame(self.root,bg=NAV,width=285)
        self.sidebar.grid(row=0,column=1,sticky="nsew")
        self.sidebar.grid_propagate(False)
        RTLLabel(self.sidebar,text="OXIW",font=(UI_FONT,24,"bold"),fg="#6FD0D0",bg=NAV).pack(anchor="e",padx=24,pady=(20,0))
        RTLLabel(self.sidebar,text="MANAGER  |  CLUB WHITE",font=(UI_FONT,8,"bold"),fg="#AAB9CD",bg=NAV).pack(anchor="e",padx=25,pady=(0,10))
        # Scrollable navigation keeps all 17 source tabs accessible on smaller screens.
        nav_wrap=tk.Frame(self.sidebar,bg=NAV)
        nav_wrap.pack(fill="both",expand=True,padx=(8,4),pady=(0,8))
        self.nav_canvas=tk.Canvas(nav_wrap,bg=NAV,highlightthickness=0,borderwidth=0)
        nav_scroll=ttk.Scrollbar(nav_wrap,orient="vertical",command=self.nav_canvas.yview)
        self.nav_canvas.configure(yscrollcommand=nav_scroll.set)
        nav_scroll.pack(side="left",fill="y")
        self.nav_canvas.pack(side="right",fill="both",expand=True)
        self.sidebar_menu=tk.Frame(self.nav_canvas,bg=NAV)
        self.nav_window=self.nav_canvas.create_window((0,0),window=self.sidebar_menu,anchor="nw")
        self.sidebar_menu.bind("<Configure>",lambda e:self.nav_canvas.configure(scrollregion=self.nav_canvas.bbox("all")))
        self.nav_canvas.bind("<Configure>",lambda e:self.nav_canvas.itemconfigure(self.nav_window,width=e.width))
        self.nav_canvas.bind("<Enter>",lambda e:self.nav_canvas.bind_all("<MouseWheel>",self._nav_mousewheel))
        self.nav_canvas.bind("<Leave>",lambda e:self.nav_canvas.unbind_all("<MouseWheel>"))
        self.nav_buttons={}
        self._nav_button("داشبورد مدیریتی",lambda:self.show_dashboard(),"▦")
        RTLLabel(self.sidebar_menu,text="فروش و امور مالی",font=(UI_FONT,9,"bold"),fg="#8094B0",bg=NAV).pack(anchor="e",fill="x",padx=16,pady=(14,5))
        for n in MAIN_ORDER:
            self._nav_button(n,lambda name=n:self.show_sheet(name),"›",small=True)
        RTLLabel(self.sidebar_menu,text="نظارت و ارزیابی",font=(UI_FONT,9,"bold"),fg="#8094B0",bg=NAV).pack(anchor="e",fill="x",padx=16,pady=(14,5))
        for n in CHECK_ORDER:
            self._nav_button(n,lambda name=n:self.show_sheet(name),"›",small=True)
        foot=tk.Frame(self.sidebar,bg=NAV)
        foot.pack(side="bottom",fill="x",padx=14,pady=(0,12))
        RTLLabel(foot,text=f"نسخه {APP_VERSION}  •  آفلاین",font=(UI_FONT,8),fg="#8294AD",bg=NAV).pack(anchor="e",pady=(0,7))
        actions=tk.Frame(foot,bg=NAV); actions.pack(fill="x")
        RTLButton(actions,text="پشتیبان‌گیری",command=self.backup_database,bg="#1A2B45",fg="#DCE6F3",activebackground="#263D60",activeforeground="white",bd=0,font=(UI_FONT,8,"bold"),cursor="hand2").pack(side="right",fill="x",expand=True,padx=(3,0),ipady=6)
        RTLButton(actions,text="بازیابی",command=self.restore_database,bg="#1A2B45",fg="#DCE6F3",activebackground="#263D60",activeforeground="white",bd=0,font=(UI_FONT,8,"bold"),cursor="hand2").pack(side="right",fill="x",expand=True,padx=(3,0),ipady=6)
        RTLButton(foot,text="سوابق تغییرات",command=self.show_audit_log,bg="#1A2B45",fg="#DCE6F3",activebackground="#263D60",activeforeground="white",bd=0,font=(UI_FONT,8),cursor="hand2").pack(fill="x",pady=(5,4),ipady=5)
        RTLButton(foot,text="تغییر رمز عبور",command=self.change_password,bg="#1A2B45",fg="#DCE6F3",activebackground="#263D60",activeforeground="white",bd=0,font=(UI_FONT,8),cursor="hand2").pack(fill="x",ipady=5)

    def _nav_mousewheel(self,event):
        self.nav_canvas.yview_scroll(int(-1*(event.delta/120)),"units")

    def _nav_button(self,label,command,icon,small=False):
        frame=tk.Frame(self.sidebar_menu,bg=NAV); frame.pack(fill="x",padx=7,pady=1)
        btn=RTLButton(frame,text=f"{label}   {icon}",command=command,anchor="e",justify="right",
          bg=NAV,fg="#E2EAF4",activebackground=NAV_ACTIVE,activeforeground="white",
          bd=0,relief="flat",font=(UI_FONT,9 if small else 10,"bold" if not small else "normal"),
          cursor="hand2",padx=12,pady=6 if small else 9)
        btn.pack(fill="x")
        self.nav_buttons[label]=btn

    def set_active_nav(self,label):
        for key,btn in self.nav_buttons.items():
            btn.configure(bg=NAV_ACTIVE if key==label else NAV,fg="#6FE0D8" if key==label else "#E2EAF4")

    def clear_body(self):
        for w in self.body.winfo_children(): w.destroy()
        for w in self.header_actions.winfo_children(): w.destroy()

    def _set_header(self,title,subtitle):
        self.page_title.configure(text=rtl(title))
        self.page_subtitle.configure(text=rtl(subtitle))

    def add_header_button(self,text,command,primary=False):
        b=RTLButton(self.header_actions,text=text,command=command,
            bg=ACCENT if primary else "#EEF3F8",fg="white" if primary else INK,
            activebackground=ACCENT_DARK if primary else "#E0E8F0",activeforeground="white" if primary else INK,
            bd=0,font=(UI_FONT,9,"bold"),cursor="hand2",padx=14,pady=9)
        b.pack(side="right",padx=4,pady=14)
        return b

    def show_dashboard(self):
        self.current_sheet=None
        self.set_active_nav("داشبورد مدیریتی")
        self.clear_body()
        self._set_header("داشبورد مدیریتی","نمای کلی اطلاعات موجود در فایل‌های کلوپ سفید | تحلیل آفلاین و لحظه‌ای")
        self.add_header_button("وارد کردن فایل اکسل",self.import_excel,True)
        self.add_header_button("خروجی اکسل",self.export_excel)
        main=self.store.get_sheet("جدول حسابداری ماهیانه")
        rows=main["rows"] if main else []
        data=rows[1:] if len(rows)>1 else []
        months=[r for r in data if r and isinstance(r[0],str) and r[0].strip()]
        totals=next((r for r in reversed(data) if r and (r[0] is None or r[0]=="") and any(isinstance(x,(int,float)) for x in r[2:])),None)
        if totals is None:
            totals=[None]*9
            for ci in [2,3,4,5,6,7,8]:
                nums=[r[ci] for r in months if len(r)>ci and isinstance(r[ci],(int,float))]
                totals[ci]=sum(nums) if nums else None
        cards=tk.Frame(self.body,bg=BG); cards.grid(row=0,column=0,sticky="ew",pady=(0,14))
        film_sales = totals[2] if len(totals)>2 and isinstance(totals[2],(int,float)) else 0
        side_sales = totals[3] if len(totals)>3 and isinstance(totals[3],(int,float)) else 0
        film_profit = totals[4] if len(totals)>4 and isinstance(totals[4],(int,float)) else 0
        side_profit = totals[5] if len(totals)>5 and isinstance(totals[5],(int,float)) else 0
        gross_profit = film_profit + side_profit
        expense_total = totals[6] if len(totals)>6 and isinstance(totals[6],(int,float)) else sum(
            r[6] for r in months if len(r)>6 and isinstance(r[6],(int,float))
        )
        balance = totals[8] if len(totals)>8 and isinstance(totals[8],(int,float)) else gross_profit-expense_total
        kpis=[
          ("فروش فیلم ثبت‌شده",film_sales,"جمع دوره‌های ثبت‌شده"),
          ("فروش جانبی ثبت‌شده",side_sales,"جمع دوره‌های ثبت‌شده"),
          ("سود دو بخش",gross_profit,"سود فیلم + سود جانبی"),
          ("هزینه‌های ثبت‌شده",expense_total,"جمع هزینه‌های ماهانه"),
          ("تراز تجمعی",balance,"سود دو بخش منهای هزینه‌ها"),
        ]
        for i in range(len(kpis)): cards.grid_columnconfigure(i,weight=1,uniform="cards")
        for i,(title,value,sub) in enumerate(kpis):
            c=tk.Frame(cards,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
            c.grid(row=0,column=i,sticky="nsew",padx=(0 if i==len(kpis)-1 else 6,0 if i==0 else 6),ipady=10)
            RTLLabel(c,text=title,font=(UI_FONT,9,"bold"),fg=MUTED,bg=PANEL,anchor="e").pack(fill="x",padx=14,pady=(12,5))
            RTLLabel(c,text=clean_num(value),font=(UI_FONT,18,"bold"),fg=RED if isinstance(value,(int,float)) and value<0 else ACCENT,bg=PANEL,anchor="e").pack(fill="x",padx=14)
            RTLLabel(c,text=sub,font=(UI_FONT,8),fg=MUTED,bg=PANEL,anchor="e").pack(fill="x",padx=14,pady=(4,10))
        middle=tk.Frame(self.body,bg=BG); middle.grid(row=1,column=0,sticky="nsew")
        middle.grid_columnconfigure(0,weight=3); middle.grid_columnconfigure(1,weight=2); middle.grid_rowconfigure(0,weight=1)
        chartbox=tk.Frame(middle,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
        chartbox.grid(row=0,column=0,sticky="nsew",padx=(0,8))
        RTLLabel(chartbox,text="روند فروش ماهانه",font=(UI_FONT,11,"bold"),fg=INK,bg=PANEL,anchor="e").pack(fill="x",padx=18,pady=(16,4))
        RTLLabel(chartbox,text="اعداد عیناً از جدول حسابداری ماهیانه خوانده می‌شوند",font=(UI_FONT,8),fg=MUTED,bg=PANEL,anchor="e").pack(fill="x",padx=18)
        canv=tk.Canvas(chartbox,bg=PANEL,highlightthickness=0,height=310)
        canv.pack(fill="both",expand=True,padx=15,pady=12)
        def draw_chart(event=None):
            canv.delete("all")
            w=max(canv.winfo_width(),400); h=max(canv.winfo_height(),250)
            usable=max([(max(0, float(r[2] or 0)) + max(0,float(r[3] or 0))) for r in months if len(r)>3] or [1])
            gap=14; barh=min(28,(h-45)//max(1,len(months))-gap)
            for i,r in enumerate(months):
                if len(r)<4: continue
                y=28+i*(barh+gap)
                movie=float(r[2] or 0); side=float(r[3] or 0); total=movie+side
                width=(w-115)*total/usable if usable else 0
                canv.create_text(w-12,y+barh/2,text=rtl(str(r[0])),anchor="e",fill=INK,font=(UI_FONT,8,"bold"))
                x=w-100-width
                # split bar, right-aligned for RTL layout
                movie_w=(w-115)*movie/usable if usable else 0
                side_w=(w-115)*side/usable if usable else 0
                canv.create_rectangle(x,y,x+movie_w,y+barh,fill="#167D8D",outline="")
                canv.create_rectangle(x+movie_w,y,x+movie_w+side_w,y+barh,fill="#A9CBD1",outline="")
                canv.create_text(8,y+barh/2,text=rtl(clean_num(total)),anchor="w",fill=MUTED,font=(UI_FONT,8))
            canv.create_rectangle(w-85,8,w-73,20,fill="#167D8D",outline=""); canv.create_text(w-91,14,text=rtl("فیلم"),anchor="e",fill=MUTED,font=(UI_FONT,8))
            canv.create_rectangle(w-160,8,w-148,20,fill="#A9CBD1",outline=""); canv.create_text(w-166,14,text=rtl("جانبی"),anchor="e",fill=MUTED,font=(UI_FONT,8))
        canv.bind("<Configure>",draw_chart); self.root.after(100,draw_chart)
        insight=tk.Frame(middle,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
        insight.grid(row=0,column=1,sticky="nsew",padx=(8,0))
        RTLLabel(insight,text="تحلیل مدیریتی خودکار",font=(UI_FONT,11,"bold"),fg=INK,bg=PANEL,anchor="e").pack(fill="x",padx=18,pady=(16,8))
        notes=[]
        if months:
            negative=[r for r in months if len(r)>8 and isinstance(r[8],(int,float)) and r[8]<0]
            if negative: notes.append(f"تراز {len(negative)} ماه از {len(months)} ماه ثبت‌شده منفی است.")
            if len(months)>=2 and len(months[-1])>8 and len(months[-2])>8:
                a,b=months[-2][8],months[-1][8]
                if isinstance(a,(int,float)) and isinstance(b,(int,float)):
                    delta=b-a
                    direction="بهبود" if delta>0 else "کاهش" if delta<0 else "بدون تغییر"
                    notes.append(f"تراز آخرین ماه نسبت به ماه قبل: {direction} به میزان {clean_num(abs(delta))}.")
            total_sales=film_sales+side_sales
            if total_sales:
                side_share=side_sales/total_sales*100
                notes.append(f"سهم فروش جانبی از کل فروش دوره‌های ثبت‌شده {side_share:.1f} درصد است.")
            margin=(gross_profit/total_sales*100) if total_sales else 0
            notes.append(f"نسبت سود دو بخش به فروش ثبت‌شده {margin:.1f} درصد است.")
            if expense_total > gross_profit:
                notes.append(f"هزینه‌های ثبت‌شده {clean_num(expense_total-gross_profit)} بیشتر از سود دو بخش است؛ این اختلاف در تراز منفی منعکس شده است.")
            else:
                notes.append(f"پس از کسر هزینه‌های ثبت‌شده، {clean_num(gross_profit-expense_total)} باقی می‌ماند.")
            month_sales=[(r[0],(r[2] or 0)+(r[3] or 0)) for r in months if len(r)>3 and isinstance(r[2],(int,float)) and isinstance(r[3],(int,float))]
            if month_sales:
                best=max(month_sales,key=lambda x:x[1])
                notes.append(f"بیشترین فروش ماهانه در داده‌های موجود مربوط به {best[0]} با {clean_num(best[1])} است.")
        if not notes: notes=["برای تحلیل مالی، اطلاعات جدول حسابداری ماهیانه را تکمیل کنید."]
        for i,n in enumerate(notes):
            f=tk.Frame(insight,bg="#F6F9FC"); f.pack(fill="x",padx=16,pady=5)
            RTLLabel(f,text="●",font=(UI_FONT,10,"bold"),fg=ACCENT,bg="#F6F9FC").pack(side="right",padx=8,pady=8)
            RTLLabel(f,text=n,font=(UI_FONT,9),fg=INK,bg="#F6F9FC",wraplength=270,justify="right",anchor="e").pack(side="right",fill="x",expand=True,padx=8,pady=8)
        RTLLabel(insight,text="تحلیل محاسباتی بر اساس داده‌های ثبت‌شده است و جایگزین بررسی اسناد و هزینه‌های خارج از اکسل نیست.",font=(UI_FONT,8),fg=MUTED,bg=PANEL,wraplength=300,justify="right",anchor="e").pack(fill="x",padx=18,pady=(12,16))
        bottom=tk.Frame(self.body,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
        bottom.grid(row=2,column=0,sticky="ew",pady=(14,0))
        total_sheets=len(self.store.all_sheets())
        total_records=sum(max(0,len(s["rows"])-s["header_row"]-1) for s in self.store.all_sheets())
        RTLLabel(bottom,text=f"{total_sheets} شیت فعال   |   {total_records:,} ردیف داده   |   اطلاعات روی همین رایانه ذخیره می‌شود",font=(UI_FONT,9),fg=MUTED,bg=PANEL,anchor="e").pack(fill="x",padx=16,pady=12)

    def show_sheet(self,name):
        sh=self.store.get_sheet(name)
        if not sh: return
        self.current_sheet=name; self.current_page=0
        if self.search_trace_id:
            try: self.search_var.trace_remove("write", self.search_trace_id)
            except Exception: pass
            self.search_trace_id=None
        self.search_var.set("")
        self.sort_column=None; self.sort_reverse=False
        self.set_active_nav(name)
        self.clear_body()
        rows=sh["rows"]; h=sh["header_row"]
        subtitle=""
        if rows and rows[0] and h>0:
            parts=[]
            for ci,val in enumerate(rows[0]):
                if val is not None and str(val).strip():
                    parts.append(f"{col_letter(ci+1)}: {val}")
            subtitle="  |  ".join(parts[:8])
        self._set_header(name,subtitle or f"{sh['group']}  •  {len(rows):,} ردیف در فایل اصلی")
        self.add_header_button("وارد کردن اکسل",self.import_excel,True)
        self.add_header_button("خروجی اکسل",self.export_excel)
        self.add_header_button("افزودن ردیف",self.add_row)
        self.add_header_button("حذف ردیف",self.delete_row)
        outer=tk.Frame(self.body,bg=BG); outer.grid(row=0,column=0,sticky="nsew")
        outer.grid_columnconfigure(0,weight=1); outer.grid_rowconfigure(1,weight=1)
        tools=tk.Frame(outer,bg=BG); tools.grid(row=0,column=0,sticky="ew",pady=(0,10))
        tools.grid_columnconfigure(0,weight=1)
        searchbox=tk.Frame(tools,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
        searchbox.pack(side="right",fill="x")
        RTLLabel(searchbox,text="جست‌وجو",font=(UI_FONT,9),fg=MUTED,bg=PANEL).pack(side="right",padx=(12,5),pady=5)
        entry=tk.Entry(searchbox,textvariable=self.search_var,relief="flat",font=(UI_FONT,9),width=26,justify="right")
        entry.pack(side="right",padx=8,pady=7)
        self.search_trace_id=self.search_var.trace_add("write",lambda *_:self._refresh_table())
        RTLLabel(tools,text="برای ویرایش هر خانه، روی آن دوبار کلیک کنید.",font=(UI_FONT,8),fg=MUTED,bg=BG).pack(side="left",padx=8)
        tablecard=tk.Frame(outer,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
        tablecard.grid(row=1,column=0,sticky="nsew")
        tablecard.grid_columnconfigure(0,weight=1); tablecard.grid_rowconfigure(0,weight=1)
        self.table=ttk.Treeview(tablecard,show="headings",selectmode="browse")
        self.table.grid(row=0,column=0,sticky="nsew")
        yscroll=ttk.Scrollbar(tablecard,orient="vertical",command=self.table.yview); yscroll.grid(row=0,column=1,sticky="ns")
        xscroll=ttk.Scrollbar(tablecard,orient="horizontal",command=self.table.xview); xscroll.grid(row=1,column=0,sticky="ew")
        self.table.configure(yscrollcommand=yscroll.set,xscrollcommand=xscroll.set)
        self.table.tag_configure("even",background="#FFFFFF")
        self.table.tag_configure("odd",background="#F7F9FC")
        self.table.bind("<Double-1>",self.edit_cell)
        self.table.bind("<Return>",self.edit_cell)
        self.pagebar=tk.Frame(outer,bg=BG); self.pagebar.grid(row=2,column=0,sticky="ew",pady=(9,0))
        self.page_label=RTLLabel(self.pagebar,text="",font=(UI_FONT,9),fg=MUTED,bg=BG)
        self.page_label.pack(side="right",padx=10)
        RTLButton(self.pagebar,text="صفحه بعد ←",command=self.next_page,bg="#E8EEF5",fg=INK,bd=0,font=(UI_FONT,9),cursor="hand2",padx=12,pady=6).pack(side="left",padx=4)
        RTLButton(self.pagebar,text="→ صفحه قبل",command=self.prev_page,bg="#E8EEF5",fg=INK,bd=0,font=(UI_FONT,9),cursor="hand2",padx=12,pady=6).pack(side="left",padx=4)
        self._configure_columns(sh)
        self._refresh_table()

    def _configure_columns(self,sh):
        rows=sh["rows"]; hi=sh["header_row"]
        headers=rows[hi] if len(rows)>hi else []
        width=max(len(headers),max((len(r) for r in rows),default=1))
        self.column_map=list(reversed(range(width))) # right-to-left visual order
        cols=[f"c{i}" for i in self.column_map]
        self.table.configure(columns=cols)
        for display_index,actual_i in enumerate(self.column_map):
            title=headers[actual_i] if actual_i<len(headers) else f"ستون {col_letter(actual_i+1)}"
            title=clean_num(title)
            self.table.heading(cols[display_index],text=rtl(title),anchor="center",command=lambda c=actual_i:self.sort_table(c))
            self.table.column(cols[display_index],width=max(95,min(230,len(title)*12+40)),minwidth=70,anchor="center",stretch=False)

    def _refresh_table(self):
        if not self.current_sheet: return
        sh=self.store.get_sheet(self.current_sheet)
        if not sh: return
        rows=sh["rows"]; hi=sh["header_row"]
        body_indices=list(range(hi+1,len(rows)))
        q=self.search_var.get().strip().casefold()
        if q:
            body_indices=[i for i in body_indices if any(q in str(v).casefold() for v in rows[i] if v is not None)]
        if self.sort_column is not None:
            ci=self.sort_column
            def sort_key(idx):
                val=rows[idx][ci] if ci < len(rows[idx]) else None
                if val is None or val == "": return (1, "")
                if isinstance(val, (int,float)): return (0, float(val))
                return (0, str(val).casefold())
            body_indices.sort(key=sort_key, reverse=self.sort_reverse)
        self.filtered_indices=body_indices
        total=len(body_indices); pages=max(1,(total+PAGE_SIZE-1)//PAGE_SIZE)
        self.current_page=max(0,min(self.current_page,pages-1))
        start=self.current_page*PAGE_SIZE; view=body_indices[start:start+PAGE_SIZE]
        self.table.delete(*self.table.get_children())
        for ri in view:
            row=rows[ri]
            headers=rows[sh["header_row"]] if len(rows)>sh["header_row"] else []
            vals=[]
            for i in self.column_map:
                value=row[i] if i<len(row) else None
                head=headers[i] if i<len(headers) else ""
                if isinstance(head,str) and "تاریخ" in head and isinstance(value,(int,float)) and 20000 <= value <= 80000:
                    d=datetime(1899,12,30)+timedelta(days=float(value)); shown=d.strftime("%m/%d")
                else:
                    shown=clean_num(value)
                vals.append(rtl(shown))
            self.table.insert("","end",iid=str(ri),values=vals,tags=("even" if ri%2==0 else "odd",))
        self.page_label.configure(text=rtl(f"{total:,} ردیف  |  صفحه {self.current_page+1:,} از {pages:,}"))
        # Treeview's horizontal scrollbar starts at the left. The data source is
        # ordered RTL, so start at the right edge where Excel column A is visible.
        self.table.xview_moveto(1.0)

    def sort_table(self, actual_col):
        if self.sort_column == actual_col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = actual_col
            self.sort_reverse = False
        self.current_page = 0
        self._refresh_table()

    def prev_page(self):
        self.current_page=max(0,self.current_page-1); self._refresh_table()
    def next_page(self):
        self.current_page+=1; self._refresh_table()

    def edit_cell(self,event):
        if not self.current_sheet: return
        item=self.table.identify_row(event.y) if getattr(event,"y",None) is not None else self.table.selection()[0] if self.table.selection() else ""
        column=self.table.identify_column(event.x) if getattr(event,"x",None) is not None else "#1"
        if not item or not column: return
        display_idx=int(column.lstrip("#"))-1
        if display_idx<0 or display_idx>=len(self.column_map): return
        actual_col=self.column_map[display_idx]
        bbox=self.table.bbox(item,column)
        if not bbox: return
        sh=self.store.get_sheet(self.current_sheet); row_idx=int(item)
        old=sh["rows"][row_idx][actual_col] if actual_col<len(sh["rows"][row_idx]) else None
        editor=tk.Entry(self.table,justify="center",font=(UI_FONT,9),bd=1,relief="solid")
        editor.place(x=bbox[0],y=bbox[1],width=bbox[2],height=bbox[3])
        editor.insert(0,"" if old is None else str(old)); editor.focus_set(); editor.select_range(0,"end")
        edit_state={"done":False}
        def commit(event=None):
            if edit_state["done"]: return
            edit_state["done"]=True
            value=editor.get().strip()
            if value=="": new=None
            else:
                try: new=int(value.replace(",",""))
                except Exception:
                    try: new=float(value.replace(",",""))
                    except Exception: new=value
            old_value=sh["rows"][row_idx][actual_col] if actual_col<len(sh["rows"][row_idx]) else None
            if new != old_value:
                while len(sh["rows"][row_idx])<=actual_col: sh["rows"][row_idx].append(None)
                self.store.backup("before_edit")
                sh["rows"][row_idx][actual_col]=new
                self.store.save_sheet(sh["name"],sh["group"],sh["source"],sh["header_row"],sh["rows"],sh["order"])
            editor.destroy(); self._refresh_table()
        def cancel(event=None):
            if edit_state["done"]: return
            edit_state["done"]=True
            editor.destroy()
        editor.bind("<Return>",commit); editor.bind("<FocusOut>",commit)
        editor.bind("<Escape>",cancel)

    def add_row(self):
        if not self.current_sheet: return
        sh=self.store.get_sheet(self.current_sheet)
        width=max((len(r) for r in sh["rows"]),default=1)
        self.store.backup("before_add_row")
        sh["rows"].append([None]*width)
        self.store.save_sheet(sh["name"],sh["group"],sh["source"],sh["header_row"],sh["rows"],sh["order"])
        self.current_page=max(0,(len(sh["rows"])-sh["header_row"]-2)//PAGE_SIZE)
        self._refresh_table()

    def delete_row(self):
        if not self.current_sheet: return
        selection=self.table.selection()
        if not selection:
            messagebox.showinfo("حذف ردیف","ابتدا یک ردیف از جدول را انتخاب کنید.",parent=self.root); return
        sh=self.store.get_sheet(self.current_sheet); row_idx=int(selection[0])
        if not messagebox.askyesno("تأیید حذف",f"ردیف {row_idx+1} حذف شود؟ این تغییر قابل بازگشت خودکار نیست.",parent=self.root): return
        self.store.backup("before_delete_row")
        sh["rows"].pop(row_idx)
        self.store.save_sheet(sh["name"],sh["group"],sh["source"],sh["header_row"],sh["rows"],sh["order"])
        self._refresh_table()

    def import_excel(self):
        path=filedialog.askopenfilename(title="انتخاب فایل اکسل",filetypes=[("Excel Workbook","*.xlsx"),("All files","*.*")])
        if not path: return
        try:
            known={s["name"]:s["header_row"] for s in self.store.all_sheets()}
            imported=read_xlsx(path,known)
            names=list(imported.keys())
            matched=sum(1 for n in names if n in known)
            mode_dialog=tk.Toplevel(self.root); mode_dialog.title("روش ورود اطلاعات"); mode_dialog.configure(bg=PANEL); mode_dialog.resizable(False,False); mode_dialog.transient(self.root); mode_dialog.grab_set()
            mode_dialog.geometry("560x410")
            RTLLabel(mode_dialog,text="فایل اکسل شناسایی شد",font=(UI_FONT,13,"bold"),fg=INK,bg=PANEL).pack(anchor="e",padx=22,pady=(18,7))
            RTLLabel(mode_dialog,text=f"{len(names)} شیت پیدا شد؛ {matched} شیت با تب‌های فعلی برنامه هم‌نام است.",font=(UI_FONT,9),fg=MUTED,bg=PANEL).pack(anchor="e",padx=22,pady=(0,8))
            preview_lines=[]
            for sn,item in list(imported.items())[:7]:
                count=max(0,len(item.get("rows",[]))-item.get("header_row",0)-1)
                preview_lines.append(f"{sn}  |  {count:,} ردیف")
            if len(imported)>7: preview_lines.append(f"و {len(imported)-7} شیت دیگر ...")
            preview=tk.Text(mode_dialog,height=7,width=58,wrap="word",font=(UI_FONT,9),bg="#F5F8FC",fg=INK,relief="flat",bd=0)
            preview.pack(fill="x",padx=22,pady=(0,10)); preview.insert("1.0",rtl("\n".join(preview_lines))); preview.configure(state="disabled")
            choice=tk.StringVar(value="merge")
            for val,txt in [("merge","افزودن ردیف‌های جدید و حذف موارد تکراری (پیشنهادی)"),("replace","جایگزینی کامل شیت‌های هم‌نام با محتوای این فایل")]:
                tk.Radiobutton(mode_dialog,text=rtl(txt),variable=choice,value=val,bg=PANEL,fg=INK,activebackground=PANEL,selectcolor="#E7F1F3",font=(UI_FONT,9),anchor="e",justify="right").pack(fill="x",padx=22,pady=7)
            result={"mode":None}
            def go(): result["mode"]=choice.get(); mode_dialog.destroy()
            RTLButton(mode_dialog,text="ادامه ورود",command=go,bg=ACCENT,fg="white",bd=0,font=(UI_FONT,9,"bold"),cursor="hand2",padx=22,pady=8).pack(anchor="e",padx=22,pady=10)
            self.root.wait_window(mode_dialog)
            if not result["mode"]: return
            # Backup the current database before changing imported rows.
            backup=self.store.backup("backup_before_import")
            stats=self.store.import_sheets(imported,result["mode"])
            messagebox.showinfo("ورود موفق",f"ورود فایل با موفقیت انجام شد.\n\nشیت‌های هم‌نام: {stats[0]}\nشیت‌های جدید: {stats[1]}\nردیف‌های ورودی/جدید: {stats[2]}\n\nنسخه پشتیبان اطلاعات قبلی ذخیره شد.",parent=self.root)
            if self.current_sheet and self.store.get_sheet(self.current_sheet):
                self.show_sheet(self.current_sheet)
            else: self.show_dashboard()
        except Exception as e:
            messagebox.showerror("خطا در ورود اکسل",f"فایل قابل ورود نبود. اطلاعات قبلی تغییری نکرده‌اند.\n\nجزئیات خطا:\n{e}",parent=self.root)

    def export_excel(self):
        path=filedialog.asksaveasfilename(title="ذخیره خروجی اکسل",defaultextension=".xlsx",initialfile="Oxiw_Manager_Export.xlsx",filetypes=[("Excel Workbook","*.xlsx")])
        if not path: return
        try:
            sheets=self.store.all_sheets()
            write_xlsx(path,sheets)
            messagebox.showinfo("خروجی آماده شد",f"فایل اکسل با {len(sheets)} شیت ذخیره شد.\n\n{path}",parent=self.root)
        except Exception as e:
            messagebox.showerror("خطا در خروجی اکسل",str(e),parent=self.root)

    def backup_database(self):
        try:
            target=self.store.backup("backup_manual")
            messagebox.showinfo("پشتیبان‌گیری انجام شد",f"نسخه پشتیبان پایگاه داده ذخیره شد:\n{target}",parent=self.root)
        except Exception as e:
            messagebox.showerror("خطا در پشتیبان‌گیری",str(e),parent=self.root)

    def restore_database(self):
        path=filedialog.askopenfilename(title="انتخاب نسخه پشتیبان",initialdir=str(self.store.folder),filetypes=[("Database backup","*.db")])
        if not path: return
        if not messagebox.askyesno("تأیید بازیابی", "اطلاعات فعلی با نسخه پشتیبان جایگزین می‌شود. قبل از بازیابی نیز از وضعیت فعلی نسخه پشتیبان تهیه خواهد شد. ادامه می‌دهید؟",parent=self.root): return
        try:
            self.store.restore_from(path)
            self.show_dashboard()
            messagebox.showinfo("بازیابی انجام شد","اطلاعات از نسخه پشتیبان انتخاب‌شده بازیابی شد.",parent=self.root)
        except Exception as e:
            messagebox.showerror("خطا در بازیابی",str(e),parent=self.root)

    def show_audit_log(self):
        win=tk.Toplevel(self.root); win.title(rtl("سوابق تغییرات | Oxiw Manager")); win.configure(bg=BG); win.geometry("900x560"); win.minsize(720,420); win.transient(self.root)
        frame=tk.Frame(win,bg=PANEL,highlightbackground=BORDER,highlightthickness=1); frame.pack(fill="both",expand=True,padx=16,pady=16)
        RTLLabel(frame,text="سوابق عملیات و تغییرات",font=(UI_FONT,13,"bold"),fg=INK,bg=PANEL,anchor="e").pack(fill="x",padx=16,pady=(14,10))
        columns=("time","action","sheet","details")
        table=ttk.Treeview(frame,columns=columns,show="headings",height=18)
        for col,title,width in [("time","زمان",155),("action","عملیات",110),("sheet","شیت",180),("details","توضیحات",400)]:
            table.heading(col,text=rtl(title)); table.column(col,width=width,anchor="center",stretch=True)
        table.pack(fill="both",expand=True,padx=12,pady=(0,12))
        rows=self.store.conn.execute("SELECT event_time,action,COALESCE(sheet_name,''),COALESCE(details,'') FROM audit ORDER BY id DESC LIMIT 500").fetchall()
        action_names={"seed":"بارگذاری اولیه","save":"ذخیره","import":"ورود اکسل","restore":"بازیابی پشتیبان","password_change":"تغییر رمز"}
        for row in rows:
            table.insert("","end",values=tuple(rtl(action_names.get(row[1],row[1]) if i==1 else str(v)) for i,v in enumerate(row)))

    def change_password(self):
        win=tk.Toplevel(self.root); win.title("تغییر رمز عبور"); win.configure(bg=PANEL); win.resizable(False,False); win.transient(self.root); win.grab_set(); win.geometry("430x340")
        RTLLabel(win,text="تغییر رمز عبور",font=(UI_FONT,13,"bold"),fg=INK,bg=PANEL).pack(pady=(22,15))
        fields=[]
        for label in ["رمز فعلی","رمز جدید","تکرار رمز جدید"]:
            RTLLabel(win,text=label,font=(UI_FONT,9,"bold"),fg=MUTED,bg=PANEL,anchor="e").pack(fill="x",padx=38)
            e=tk.Entry(win,show="●",font=(UI_FONT,11),justify="center",relief="solid",bd=1)
            e.pack(fill="x",padx=38,pady=(4,11),ipady=6); fields.append(e)
        def save():
            old,new,again=[e.get() for e in fields]; enc=self.store.setting("password_hash")
            if not verify_password(old,enc): messagebox.showerror("خطا","رمز فعلی نادرست است.",parent=win); return
            if len(new)<8 or new!=again: messagebox.showwarning("رمز جدید","رمز جدید باید حداقل ۸ نویسه و با تکرار آن یکسان باشد.",parent=win); return
            self.store.set_setting("password_hash",password_hash(new)); self.store.log("password_change",None,"رمز عبور تغییر کرد"); win.destroy()
            messagebox.showinfo("انجام شد","رمز عبور تغییر کرد.",parent=self.root)
        RTLButton(win,text="ذخیره رمز جدید",command=save,bg=ACCENT,fg="white",bd=0,font=(UI_FONT,9,"bold"),cursor="hand2",pady=8).pack(fill="x",padx=38,pady=8)


def main():
    root=tk.Tk(); root.withdraw()
    try:
        store=Store()
        if not authenticate(root,store):
            root.destroy(); return
        root.deiconify()
        app=OxiwApp(root,store)
        def close_app():
            try:
                store.conn.commit()
                store.conn.close()
            finally:
                root.destroy()
        root.protocol("WM_DELETE_WINDOW",close_app)
        root.mainloop()
    except Exception as e:
        try: messagebox.showerror(APP_NAME,"اجرای برنامه با خطا مواجه شد:\n"+str(e),parent=root)
        except Exception: print(e)
        try: root.destroy()
        except Exception: pass

if __name__ == "__main__":
    main()
