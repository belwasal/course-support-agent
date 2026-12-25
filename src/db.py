import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SQL_FILE = BASE_DIR / "shop" / "shop.sql"
DEFAULT_DB = BASE_DIR / "shop.db"

def init_db(db_path: Path = DEFAULT_DB) -> Path:
    if db_path.exists():
        db_path.unlink()
    sql_script = SQL_FILE.read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as conn:
        conn.executescript(sql_script)
    return db_path

def get_connection(db_path: Path = DEFAULT_DB) -> sqlite3.Connection:
    if not db_path.exists():
        init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
