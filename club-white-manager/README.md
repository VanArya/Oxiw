# Oxiw Manager

Windows desktop management starter for Club White (کلوپ سفید).

## Included MVP
- Python/Tkinter desktop interface
- First-launch administrator account and password (PBKDF2 hash)
- Local SQLite database
- Daily film/accessory sales by category and shift
- Expense entry
- Basic sales/expense dashboard and category summary
- Daily staff/task supervision records

## Run
Python 3.11+ with Tkinter: `python main.py`

## Build Windows EXE
`pip install pyinstaller`
`pyinstaller --noconsole --onefile --name "Oxiw Manager" main.py`

Excel import, detailed monthly finance, visual charts, PDF/Excel exports, staff performance scoring and AI insights are future phases and are not yet included.
