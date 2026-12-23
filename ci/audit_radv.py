#!/usr/bin/env python3
"""Package a pinned Mesa RADV build; never install it on the host."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/radv-package"
OUT.mkdir(parents=True, exist_ok=True)
MESA_SHA = "bd830ce2eead03d775486234902fe22215e334b8"
PATCH = ROOT / "mesa-bridge/patches/0001-radv-darwin-iokit.patch"
RADV = ROOT / "build/mesa/build/src/amd/vulkan/libvulkan_radeon.dylib"


def run(*args, check=True):
    p = subprocess.run(args, text=True, capture_output=True)
    if check and p.returncode:
        raise RuntimeError(f"{' '.join(map(str, args))}: {p.stderr}")
    return {"exit_code": p.returncode, "stdout": p.stdout, "stderr": p.stderr}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


for name in ("radv-configure.log", "radv-build.log"):
    src = ROOT / "build" / name
    if src.exists():
        shutil.copy2(src, OUT / name)

manifest = {
    "source_commit": os.getenv("GITHUB_SHA"),
    "mesa_repository": "https://github.com/mirror/mesa.git",
    "mesa_commit": MESA_SHA,
    "patch_sha256": digest(PATCH),
    "build_parameters": ["vulkan-drivers=amd", "gallium-drivers=", "llvm=disabled", "platforms="],
    "gpu_tested": False,
    "metal_tested": False,
    "windowserver_tested": False,
}

if RADV.exists():
    libdir = OUT / "lib"
    libdir.mkdir(exist_ok=True)
    target = libdir / RADV.name
    shutil.copy2(RADV, target)
    run("install_name_tool", "-id", "@loader_path/libvulkan_radeon.dylib", str(target))
    before = run("otool", "-L", str(target))["stdout"]
    for line in before.splitlines()[1:]:
        dep = line.strip().split(" (", 1)[0]
        if "libzstd.1.dylib" in dep:
            zstd = Path(dep) if dep.startswith("/") else Path("/opt/local/lib/libzstd.1.dylib")
            if not zstd.exists():
                raise RuntimeError(f"libzstd not found: {zstd}")
            shutil.copy2(zstd.resolve(), libdir / "libzstd.1.dylib")
            run("install_name_tool", "-change", dep, "@loader_path/libzstd.1.dylib", str(target))
    linked = run("otool", "-L", str(target))["stdout"]
    for line in linked.splitlines()[1:]:
        dep = line.strip().split(" (", 1)[0]
        if not dep.startswith(("/System/Library/", "/usr/lib/", "@loader_path/")):
            raise RuntimeError(f"unbundled dynamic dependency: {dep}")
    files = {}
    for f in libdir.iterdir():
        files[f.name] = {"sha256": digest(f), "bytes": f.stat().st_size, "file": run("file", str(f)), "uuid": run("dwarfdump", "--uuid", str(f)), "linked_libraries": run("otool", "-L", str(f))}
        if "x86_64" not in files[f.name]["file"]["stdout"]:
            raise RuntimeError(f"not x86_64: {f}")
    manifest["files"] = files
    # Loading proves only that dyld can resolve the package on this runner.
    try:
        ctypes.CDLL(str(target), mode=os.RTLD_NOW | os.RTLD_LOCAL)
        manifest["runner_dlopen"] = {"passed": True}
    except OSError as e:
        manifest["runner_dlopen"] = {"passed": False, "error": str(e)}
    if not manifest["runner_dlopen"]["passed"]:
        raise RuntimeError(manifest["runner_dlopen"]["error"])

(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
if not RADV.exists():
    raise SystemExit("RADV binary not produced; see build logs")
