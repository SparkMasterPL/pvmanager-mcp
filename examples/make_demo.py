"""Generate three synthetic files for checksum tests. Never overwrite files."""
from pathlib import Path


def generate(folder):
    folder.mkdir()
    prefix = bytes(32) + b"EXCH"
    for alias, body in (("base", b"v1"), ("copy", b"v1"), ("change", b"v2")):
        with (folder / (alias + ".sav")).open("xb") as f:
            f.write(prefix + body)


if __name__ == "__main__":
    generate(Path("synthetic-demo"))
