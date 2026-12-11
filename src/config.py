"""Paths and settings used by every step of the pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql"
EXCEL_DIR = ROOT / "excel"
DASHBOARD_DIR = ROOT / "dashboard"

RAW_FILE = RAW_DIR / "Sample - Superstore.xlsx"

# Public copy of Tableau's "Sample - Superstore" workbook (sheets: Orders, Returns, People).
DATA_URL = "https://raw.githubusercontent.com/afcks/SampleData/main/Sample%20Database.xlsx"
MANUAL_DOWNLOAD_HELP = (
    "Could not download the dataset automatically.\n"
    "Download 'Sample - Superstore' (Excel, sheets Orders / Returns / People) yourself, e.g. from\n"
    "  https://github.com/afcks/SampleData  (file: 'Sample Database.xlsx')\n"
    "or from the Tableau Community, and save it as:\n"
    f"  {RAW_FILE}\n"
)

# MySQL connection (password is read from the MYSQL_PASSWORD env variable or asked for)
MYSQL_HOST = "localhost"
MYSQL_PORT = 3306
MYSQL_USER = "root"
MYSQL_DB = "ecommerce_analytics"
