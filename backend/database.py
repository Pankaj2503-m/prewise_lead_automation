import os, sqlite3
from pathlib import Path
DB_PATH=os.getenv('DATABASE_PATH','database/leads.db')
def connect():
    Path(DB_PATH).parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DB_PATH,timeout=5); db.row_factory=sqlite3.Row; return db
def init_db():
    with connect() as d:
        d.executescript('''CREATE TABLE IF NOT EXISTS leads(id TEXT PRIMARY KEY,source TEXT NOT NULL,identity TEXT,idem_key TEXT UNIQUE,raw_text TEXT,fields TEXT,score INTEGER,tier TEXT,reason TEXT,confidence REAL,status TEXT,owner TEXT,created_at TEXT,updated_at TEXT);
        CREATE UNIQUE INDEX IF NOT EXISTS lead_identity ON leads(identity) WHERE identity IS NOT NULL;
        CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY AUTOINCREMENT,lead_id TEXT,kind TEXT,detail TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY AUTOINCREMENT,lead_id TEXT,error TEXT,created_at TEXT,resolved INTEGER DEFAULT 0);''')
def record_error(lead_id, error):
    from datetime import datetime, timezone
    with connect() as d:
        d.execute('INSERT INTO errors(lead_id,error,created_at) VALUES(?,?,?)',(lead_id,str(error)[:250],datetime.now(timezone.utc).isoformat()))
