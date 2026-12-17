# Contributing

Run tests in a disposable session. The smoke test edits the factory scene and saves temporary files.

    blender --background --factory-startup --python-exit-code 1 --python tests/runtime_smoke.py

For a release, update the manifest, README and changelog, then run Python 3.11 or newer.

    python3 package_release.py
    python3 package_release.py --check

Commit both ZIPs with their matching sources. The interactive test requires a fresh Blender profile with the extension installed and enabled. Set VIEWPORT_WARNING_TEST=1 only in this isolated test environment. The test changes the scene and exits Blender without saving.
