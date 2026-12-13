import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from pvmanager_mcp import desktop


def row(reading, kind="Text", enabled=True):
    return {"reading": reading, "kind": kind, "enabled": enabled, "name": "PRIVATE"}


class WindowsTests(unittest.TestCase):
    def test_numeric(self):
        summary = desktop.summarize([row("12,50kWp"), row("75%"), row("5.5kWp")])
        self.assertEqual(summary["displayed_quantities"], {"kWp": ["12,50", "5.5"], "%": ["75"]})

    def test_exclude_free_text_and_edits(self):
        summary = desktop.summarize([row("PRIVATE 12V"), row("9V", "Edit"), row("400EUR"), row("x")])
        self.assertNotIn("PRIVATE", json.dumps(summary))
        self.assertEqual(summary["displayed_quantities"], {})

    def test_enabled(self):
        result = desktop.summarize([row("", "Edit"), row("", "Edit", False)])
        self.assertEqual(result["controls"]["Edit"], {"visible": 2, "enabled": 1})

    def test_shape(self):
        for items in [[], {}, [row("", "PRIVATE")], [row("", "Edit", "yes")], [row("1W")] * 10001]:
            with self.subTest(count=len(items)), self.assertRaises(ValueError):
                desktop.summarize(items)

    def test_packaged(self):
        script = Path(desktop.__file__).with_name("inventory.ps1")
        self.assertIn("IsPassword", script.read_text(encoding="ascii"))

    @unittest.skipUnless(os.name == "nt", "Windows PowerShell only")
    def test_native_script_parses(self):
        script = Path(desktop.__file__).with_name("inventory.ps1")
        command = "$null=[scriptblock]::Create([IO.File]::ReadAllText($env:TEST_SCRIPT));if(!$?){exit 1}"
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                       env=dict(os.environ, TEST_SCRIPT=str(script)), check=True, timeout=20)

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_native_adapter_projection(self):
        sample = {"rows": [row("88W")]}
        with patch.object(desktop.subprocess, "run") as run:
            run.return_value.stdout = json.dumps(sample).encode()
            self.assertEqual(desktop.snapshot()["displayed_quantities"], {"W": ["88"]})
            self.assertIn("-NonInteractive", run.call_args.args[0])

    @unittest.skipIf(os.name == "nt", "Non-Windows only")
    def test_non_windows(self):
        with self.assertRaises(RuntimeError):
            desktop.snapshot()
