# Club White Manager

A Persian-first Windows desktop management application for Club White (کلوپ سفید). Initial implementation uses Python + PySide6 + SQLite and is designed to package as a standalone Windows executable.

## Features planned / MVP scope
- Single-owner login with salted PBKDF2 password hashing; first-run setup creates the administrator account.
- Daily movie sales by customer and category: Iranian movie/series, foreign movie/series, animation, music; start/end-of-day markers.
- Daily ancillary sales by category, customer count, and shift.
- Daily/monthly rollups, revenue/profit/cost/balance reports, trend charts, and Excel/PDF export.
- Expenses with category, amount, date, and notes.
- Staff supervision checklist: daily/weekly/individual tasks, completed/partial/not done scoring, sales-sheet error counts and error rate.
- AI management insights with configurable provider/API key; core reporting works without AI.
- Persian calendar/date entry and import workflow for existing Excel history.

## Run on Windows
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

First launch asks to create the administrator login. Keep the database file and backups private. The app is local-first; AI analysis only sends summarized data when explicitly enabled.

## Existing workbook mapping
- `ریزفروش فیلم روزانه`: individual customer rows across film/series/animation/music categories, daily date and totals.
- `فیلم روزانه` and `جانبی روزانه`: day totals, customer counts, average basket, and 90% / 35% estimated gross margin respectively.
- `ریز فروش جانبی`: ancillary item categories and date-wise daily records.
- `کلی [month]`: morning/evening sales, movie/ancillary split, total sales, estimated daily profit, expenses and balance.
- `جدول حسابداری ماهیانه`: monthly movie/ancillary sales, gross profit, expenses, and balance.
- Supervision workbook: daily shared tasks, weekly tasks, assigned tasks, staff sheet-error rate and weekly summary. Status scores: done=1, partial=0.5, not done=0; unfilled days/tasks excluded.

## Important accounting rule
Workbook assumptions currently use 90% gross margin for film/file sales and 35% for physical ancillary sales. These are configurable business assumptions, not automatically verified net profit. Installation/services and other product categories should have separate editable margin settings before financial reporting is relied upon.
