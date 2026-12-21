#!/bin/bash
set -eu
cd "$(dirname "$0")"
for rt in /usr/bin/python3 python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"; do
  if "$rt" -I -B -c 'import sys,sqlite3,hashlib,zoneinfo; assert sys.version_info>=(3,9) and hasattr(hashlib,"pbkdf2_hmac") and sqlite3.sqlite_version_info>=(3,35); zoneinfo.ZoneInfo("Asia/Bangkok")' 2>/dev/null; then
    exec "$rt" -E -s -B preview.py "$@"
  fi
done
echo '需要 Python 3.9+、SQLite 3.35+ 和曼谷时区数据。'
exit 1
