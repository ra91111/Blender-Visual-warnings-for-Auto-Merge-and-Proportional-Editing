"""Build the installer and source snapshot or verify their contents."""
from pathlib import Path
import sys
import tomllib
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
manifest = tomllib.loads((ROOT / "blender_manifest.toml").read_text())
version = manifest["version"]
installer = f"{manifest['id']}-{version}.zip"
source = f"viewport_warning_github_source-{version}.zip"
runtime = ["__init__.py", "blender_manifest.toml", "LICENSE.txt"]
files = runtime + [installer, "README.md", "CHANGELOG.md", "SECURITY.md",
                   "CONTRIBUTING.md", "tests/runtime_smoke.py", "tests/interactive.py",
                   ".github/workflows/blender-runtime.yml", "package_release.py"]


def package(name, entries):
    if "--check" not in sys.argv:
        with ZipFile(ROOT / name, "w") as archive:
            for entry in entries:
                archive.writestr(ZipInfo(entry), (ROOT / entry).read_bytes(), ZIP_DEFLATED)
    with ZipFile(ROOT / name) as archive:
        if sorted(archive.namelist()) != sorted(entries):
            raise ValueError(f"Unexpected contents in {name}")
        for entry in entries:
            if archive.read(entry) != (ROOT / entry).read_bytes():
                raise ValueError(f"Stale {entry} in {name}")
    print("Verified", name)


if __name__ == "__main__":
    package(installer, runtime)
    package(source, files)
