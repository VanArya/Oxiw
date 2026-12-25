import importlib.util
import json
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("oxiw_manager", APP_DIR / "oxiw_manager.py")
oxiw = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(oxiw)


class OxiwSmokeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="oxiw-smoke-")
        self.old_data_dir = oxiw.user_data_dir
        oxiw.user_data_dir = lambda: Path(self.tmp.name)
        self.store = oxiw.Store()

    def tearDown(self):
        try:
            self.store.conn.close()
        except Exception:
            pass
        oxiw.user_data_dir = self.old_data_dir
        self.tmp.cleanup()

    def test_seed_has_all_17_original_sheets(self):
        sheets = self.store.all_sheets()
        self.assertEqual(len(sheets), 17)
        self.assertEqual(sum(len(s["rows"]) for s in sheets), 6212)
        self.assertEqual([s["name"] for s in sheets[:11]], oxiw.MAIN_ORDER)
        self.assertEqual([s["name"] for s in sheets[11:]], oxiw.CHECK_ORDER)

    def test_reimport_original_workbooks_is_idempotent(self):
        main = oxiw.read_xlsx(str(APP_DIR / "data" / "ClubWhite_Main_Source.xlsx"))
        check = oxiw.read_xlsx(str(APP_DIR / "data" / "ClubWhite_Checklist_Source.xlsx"))
        self.assertEqual(self.store.import_sheets(main, "merge"), (11, 0, 0))
        self.assertEqual(self.store.import_sheets(check, "merge"), (6, 0, 0))

    def test_export_preserves_original_workbook_parts_and_values(self):
        sh = self.store.get_sheet("فیلم روزانه")
        sh["rows"][1][2] = sh["rows"][1][2] + 1
        self.store.save_sheet(sh["name"], sh["group"], sh["source"], sh["header_row"], sh["rows"], sh["order"])
        out = Path(self.tmp.name) / "roundtrip.xlsx"
        oxiw.write_xlsx(str(out), self.store.all_sheets())
        with zipfile.ZipFile(out) as zf:
            wb = ET.fromstring(zf.read("xl/workbook.xml"))
            ns = {"m": oxiw.NS_SHEET}
            names = [e.attrib["name"] for e in wb.find("m:sheets", ns)]
            self.assertEqual(len(names), 17)
            self.assertGreaterEqual(sum(n.startswith("xl/charts/") for n in zf.namelist()), 5)
            self.assertGreaterEqual(sum(n.startswith("xl/tables/") for n in zf.namelist()), 18)
            self.assertIn("xl/styles.xml", zf.namelist())
        roundtrip = oxiw.read_xlsx(str(out))
        self.assertEqual(len(roundtrip), 17)
        self.assertEqual(roundtrip["فیلم روزانه"]["rows"][1][2], sh["rows"][1][2])
        self.assertEqual(roundtrip["وظایف روزانه"]["rows"][0][0], "وظایف روزانه و مشترک")

    def test_export_repairs_unsupported_google_filter_formulas(self):
        out = Path(self.tmp.name) / "formula-repair.xlsx"
        oxiw.write_xlsx(str(out), self.store.all_sheets())
        with zipfile.ZipFile(out) as zf:
            wb, rels, mapping = oxiw._read_ooxml_workbook(zf)
            path = next(p for name, p, _rid in mapping if name == "کلی آذر")
            root = ET.fromstring(zf.read(path))
            ns = {"m": oxiw.NS_SHEET}
            cells = {c.attrib.get("r"): c for c in root.findall(".//m:c", ns)}
            self.assertEqual(cells["H2"].find("m:f", ns).text, "D2+E2")
            self.assertEqual(cells["I2"].find("m:f", ns).text, "B2+C2")
            self.assertEqual(cells["H2"].find("m:v", ns).text, "3170")
            all_xml = "\n".join(zf.read(n).decode("utf-8", "ignore") for n in zf.namelist() if n.endswith(".xml"))
            self.assertNotIn("DUMMYFUNCTION", all_xml)

    def test_new_imported_sheet_is_not_dropped_on_export(self):
        items = self.store.all_sheets()
        items.append({"name": "برگه واردشده", "group": "واردشده از اکسل", "source": "custom.xlsx", "header_row": 0, "order": 99, "rows": [["عنوان"], ["داده"]]})
        out = Path(self.tmp.name) / "with-extra.xlsx"
        oxiw.write_xlsx(str(out), items)
        back = oxiw.read_xlsx(str(out))
        self.assertIn("برگه واردشده", back)
        self.assertEqual(back["برگه واردشده"]["rows"][1][0], "داده")

    def test_reopening_store_preserves_edits_without_reseeding(self):
        sh = self.store.get_sheet("فیلم روزانه")
        original = sh["rows"][1][2]
        sh["rows"][1][2] = original + 13
        self.store.save_sheet(sh["name"], sh["group"], sh["source"], sh["header_row"], sh["rows"], sh["order"])
        self.store.conn.close()
        self.store = oxiw.Store()
        reopened = self.store.get_sheet("فیلم روزانه")
        self.assertEqual(reopened["rows"][1][2], original + 13)
        self.assertEqual(len(self.store.all_sheets()), 17)

    def test_backup_and_restore(self):
        sh = self.store.get_sheet("فیلم روزانه")
        before = sh["rows"][1][2]
        backup = self.store.backup("test")
        sh["rows"][1][2] = before + 77
        self.store.save_sheet(sh["name"], sh["group"], sh["source"], sh["header_row"], sh["rows"], sh["order"])
        self.store.restore_from(backup)
        self.assertEqual(self.store.get_sheet("فیلم روزانه")["rows"][1][2], before)

    def test_backups_created_in_same_second_get_unique_names(self):
        first = self.store.backup("quick")
        second = self.store.backup("quick")
        self.assertNotEqual(first, second)
        self.assertTrue(first.exists())
        self.assertTrue(second.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
