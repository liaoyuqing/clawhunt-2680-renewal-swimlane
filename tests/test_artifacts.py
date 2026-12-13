# -*- coding: utf-8 -*-
"""Artifact checks: delivered files exist and the AC checker passes."""
import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIAGRAM = ROOT / "diagram"
DOCS = ROOT / "docs"


def test_diagram_files_exist():
    for name in ("renewal-swimlane.drawio", "renewal-swimlane.svg",
                 "renewal-swimlane.png", "renewal-swimlane.pdf"):
        path = DIAGRAM / name
        assert path.is_file() and path.stat().st_size > 5000, name


def test_csv_mirrors_exist():
    for name in ("01-步骤说明表", "02-状态枚举表", "03-状态流转表",
                 "04-提醒规则表", "05-升级规则表"):
        path = DOCS / (name + ".csv")
        assert path.is_file()
        assert len(path.read_text(encoding="utf-8-sig").splitlines()) > 1


def test_workbook_has_six_sheets():
    with zipfile.ZipFile(DOCS / "renewal-process-tables.xlsx") as zf:
        xml = zf.read("xl/workbook.xml").decode("utf-8")
    assert xml.count("<sheet ") == 6


def test_ac_checker_passes():
    # 子进程统一按 UTF-8 输出，避免 Windows 控制台默认 cp936 让读取线程解码失败
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    proc = subprocess.run([sys.executable, str(ROOT / "tools" / "check_ac.py")],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)
    out = (proc.stdout or "") + (proc.stderr or "")
    assert proc.returncode == 0, out
    assert "TOTAL 28/28 PASS" in out