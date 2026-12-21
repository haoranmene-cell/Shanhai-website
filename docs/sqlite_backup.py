"""Operator-side encrypted-volume snapshot helper; keep target on a distinct approved encrypted disk."""
import os,sqlite3,sys
from pathlib import Path
if len(sys.argv)!=3: raise SystemExit("python3 deploy/sqlite_backup.py SOURCE_DB NEW_BACKUP_FILE")
os.umask(0o077)
src,dst=map(Path,sys.argv[1:])
if not src.is_file() or dst.exists(): raise SystemExit("source missing, or unsafe destination")
with sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True) as a, sqlite3.connect(dst) as b:
    a.backup(b)
    if b.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise SystemExit("backup failed integrity check")
print("Backup passed SQLite integrity check")
