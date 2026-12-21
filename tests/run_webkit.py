"""Capture the 4214 private test tenant using the built-in Mac WebKit engine."""
from pathlib import Path
import os
import signal
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
(root / "screenshots").mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix="sh-webkit-") as temp:
    exe = str(Path(temp) / "webkit")
    env = dict(os.environ, SHANHAI_WHATSAPP="12025550123", CLANG_MODULE_CACHE_PATH=str(Path(temp)/"module-cache"))
    subprocess.run(["swiftc", str(root / "tests/browser.swift"), "-o", exe], check=True, env=env)
    with subprocess.Popen([sys.executable, "-B", "preview.py", "--qa"], cwd=root,
                          stdout=subprocess.PIPE, text=True, env=env) as server:
        try:
            folder = server.stdout.readline().strip()
            if not folder:
                raise RuntimeError("No test database. Check that localhost port 4214 is free.")
            subprocess.run([exe, folder, str(root/"screenshots")], check=True, timeout=165)
        finally:
            if server.poll() is None:
                server.send_signal(signal.SIGINT)
                server.wait(timeout=8)

