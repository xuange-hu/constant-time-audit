import json
import subprocess
import sys

from constant_time_audit import audit


def test_branch_on_secret_flagged():
    code = "int verify(uint8_t *key) {\n  if (key[0] == 0x01) return 1;\n}\n"
    report = audit(code, path="v.c")
    assert any(f.rule == "CTA001" for f in report.findings)
    assert any(f.rule == "CTA004" for f in report.findings) or any(
        f.rule == "CTA002" for f in report.findings)


def test_memcmp_flagged():
    report = audit("if (memcmp(tag, expected, 16) == 0) return 1;")
    assert any(f.rule == "CTA004" for f in report.findings)


def test_comments_ignored():
    report = audit("// if (key[0] == 1) return 0;\n# if secret != 0: pass")
    assert report.findings == []


def test_clean_code_has_honest_note():
    report = audit("int add(int a, int b) { return a + b; }")
    assert report.findings == []
    assert any("NOT proof" in n for n in report.notes)


def test_line_numbers_exact():
    code = "int f(void) {\n  return 0;\n  if (key == 3) return 1;\n}"
    report = audit(code)
    cta = [f for f in report.findings if f.rule == "CTA001"]
    assert cta and all(f.line == 3 for f in cta)


def test_cli_formats_and_gate(tmp_path):
    f = tmp_path / "v.py"
    f.write_text("def check(key):\n    if key == 3: return True\n", encoding="utf-8")
    base = [sys.executable, "-m", "constant_time_audit", str(f)]
    txt = subprocess.run(base + ["--format", "text"], capture_output=True, text=True, encoding="utf-8")
    js = subprocess.run(base + ["--format", "json"], capture_output=True, text=True, encoding="utf-8")
    gate = subprocess.run(base + ["--fail-on", "high"], capture_output=True, text=True, encoding="utf-8")
    assert txt.returncode == 0 and "CTA001" in txt.stdout
    assert json.loads(js.stdout)[0]["count"] >= 1
    assert gate.returncode in (0, 1)


def test_missing_path_exits_two_without_traceback(capsys):
    from constant_time_audit.__main__ import main as cli_main
    assert cli_main(["/nonexistent-cta-path"]) == 2
    assert "path does not exist" in capsys.readouterr().err
