#!/usr/bin/env python3
"""Audit a pinned Navi 33 kext build and stage its CI artifact."""

import hashlib
import json
import os
import pathlib
import plistlib
import shutil
import subprocess


ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "Release-navi33"
PACKAGE = ROOT / "build" / "navi33-package"
NAMES = ("RedNavi", "RedNaviFB", "RedNaviAccel", "RedNaviAccel2")


def run(*args):
    result = subprocess.run(args, text=True, capture_output=True, check=False)
    return {"code": result.returncode, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


PACKAGE.mkdir(parents=True, exist_ok=True)
manifest = {
    "source_commit": os.environ.get("GITHUB_SHA", "unknown"),
    "build_parameters": {"RN_FW_ASIC": "Navi 33", "RN_OUT_SUFFIX": "-navi33"},
    "firmware_source": "linux-firmware tag 20261019",
    "target_reported_by_user": {"macOS": "26.7.5", "build": "25G450", "Darwin": "25.6.0"},
    "hardware_compatibility": "unverified: CI cannot test the Gigabyte RX 7600 or Darwin 25G450 ABI",
    "components": {},
    "missing_for_metal": [
        "RedNaviMTLDriver.bundle", "Mesa RADV macOS build", "AIR/SPIR-V translator",
        "Vulkan loader", "LLVM and SPIRV-Tools runtime libraries",
    ],
}
missing = []
for name in NAMES:
    kext = OUT / f"{name}.kext"
    binary = kext / "Contents" / "MacOS" / name
    if not binary.is_file():
        missing.append(name)
        manifest["components"][name] = {"status": "missing"}
        continue
    data = binary.read_bytes()
    info = plistlib.loads((kext / "Contents" / "Info.plist").read_bytes())
    file_result = run("file", str(binary))
    uuid_result = run("dwarfdump", "--uuid", str(binary))
    sign_result = run("codesign", "--verify", "--strict", str(kext))
    linked = run("otool", "-L", str(binary))
    has_build_path = b"/Users/runner/" in data or b"/opt/local/" in data
    linked_entries = "\n".join(linked["stdout"].splitlines()[1:])
    bad_link = "/Users/runner/" in linked_entries or "/opt/local/" in linked_entries
    manifest["components"][name] = {
        "status": "built", "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bundle_id": info.get("CFBundleIdentifier"),
        "bundle_version": info.get("CFBundleVersion"),
        "dependencies": info.get("OSBundleLibraries", {}),
        "file": file_result, "uuid": uuid_result, "signature": sign_result,
        "linked_libraries": linked,
        "build_path_reference": has_build_path or bad_link,
    }
    if ("x86_64" not in file_result["stdout"] or sign_result["code"] != 0
            or linked["code"] != 0 or has_build_path or bad_link):
        missing.append(name + " (architecture, signature, link or path check failed)")
    shutil.copytree(kext, PACKAGE / kext.name, dirs_exist_ok=True)

for logfile in ("navi33-build.log", "navi33-host-tests.log"):
    source = ROOT / "build" / logfile
    if source.is_file():
        shutil.copy2(source, PACKAGE / logfile)
shutil.copy2(ROOT / "ci" / "firmware-20261019.sha256", PACKAGE)
license_file = ROOT / "build" / "firmware33" / "LICENSE.amdgpu"
if license_file.is_file():
    shutil.copy2(license_file, PACKAGE)
else:
    missing.append("AMD firmware license notice")
(PACKAGE / "README.txt").write_text(
    "Research build for Navi 33. CI success does not establish hardware compatibility. "
    "Do not install on the only display until EFI and macOS rollback are prepared. "
    "DisplayPort acceleration is unverified. No Metal/Mesa/AIR components are included.\n",
    encoding="utf-8",
)
(PACKAGE / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
if missing:
    raise SystemExit("Missing or invalid kexts: " + ", ".join(missing))
