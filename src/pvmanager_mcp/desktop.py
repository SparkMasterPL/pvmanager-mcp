"""Opt-in local snapshot. Expose a fixed vocabulary and standalone quantities."""
import json
import os
from pathlib import Path
import re
import subprocess

KINDS = frozenset("Button Edit ComboBox CheckBox TabItem DataItem TreeItem Text RadioButton Window".split())
READING = re.compile(r"([-+]?[0-9]{1,9}(?:[,.][0-9]{1,6})?)(kWp|Wp|kW|W|kWh|MWh|V|A|Hz|%)")


def summarize(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("Invalid UI inventory.")
    controls, quantities = {}, {}
    for row in rows:
        kind = row["kind"]
        if kind not in KINDS or type(row["enabled"]) is not bool:
            raise ValueError("Invalid control.")
        counts = controls.setdefault(kind, {"visible": 0, "enabled": 0})
        counts["visible"] += 1
        counts["enabled"] += int(row["enabled"])
        if kind == "Text" and (match := READING.fullmatch(row["reading"])):
            quantities.setdefault(match[2], []).append(match[1])
    return {"controls": controls, "displayed_quantities": quantities}


def snapshot():
    if os.name != "nt":
        raise RuntimeError("The live adapter requires Windows.")
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run(
        [str(powershell), "-NoProfile", "-NonInteractive", "-File", str(Path(__file__).with_name("inventory.ps1"))],
        stdin=subprocess.DEVNULL, capture_output=True, timeout=30, check=True,
    )
    return summarize(json.loads(result.stdout.decode("utf-8-sig"))["rows"])
