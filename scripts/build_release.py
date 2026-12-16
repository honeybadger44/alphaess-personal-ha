"""Build reviewable source-upload and manual-install ZIPs from Git-tracked files."""

import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "alphaess_personal"
PACKAGE = f"custom_components/{DOMAIN}/"


def main():
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    files = [name for name in files if name and (ROOT / name).is_file()]
    if any(
        name.startswith(("private/", ".venv/", ".git/", "dist/")) and name != "private/.gitkeep"
        for name in files
    ):
        raise SystemExit("Refusing release with private/development paths")
    version = json.loads((ROOT / PACKAGE / "manifest.json").read_text())["version"]
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    archives = {}
    for kind in ("source", "manual-install"):
        path = out / f"alphaess-personal-ha-{version}-{kind}.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in files:
                if name.startswith("private/"):
                    continue
                if kind == "source" or name.startswith(PACKAGE) or name == "LICENSE":
                    archive.write(ROOT / name, name)
        archives[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        print(path)
    (out / "SHA256SUMS.json").write_text(json.dumps(archives, indent=2) + "\n")


if __name__ == "__main__":
    main()
