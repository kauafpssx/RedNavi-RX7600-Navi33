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
    pending = [target]
    visited = set()
    while pending:
        current = pending.pop()
        if current.name in visited:
            continue
        visited.add(current.name)
        run("install_name_tool", "-id", f"@loader_path/{current.name}", str(current))
        before = run("otool", "-L", str(current))["stdout"]
        for line in before.splitlines()[1:]:
            dep = line.strip().split(" (", 1)[0]
            if dep.startswith("/opt/local/lib/"):
                source = Path(dep)
                if not source.exists():
                    raise RuntimeError(f"MacPorts dependency not found: {dep}")
                bundled = libdir / source.name
                if not bundled.exists():
                    shutil.copy2(source.resolve(), bundled)
                run("install_name_tool", "-change", dep, f"@loader_path/{source.name}", str(current))
                pending.append(bundled)
            elif not dep.startswith(("/System/Library/", "/usr/lib/", "@loader_path/")):
                raise RuntimeError(f"unbundled dynamic dependency: {dep}")
        linked = run("otool", "-L", str(current))["stdout"]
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
