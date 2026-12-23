#!/usr/bin/env python3
"""Assemble a relocatable, non-installing Navi 33 physical-test kit."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/hardware-package"
RADV_IN = ROOT / "build/hardware-input/radv"
KEXT_IN = ROOT / "build/hardware-input/kexts"
SOURCE_SHA = "2beaeed0717e79d4d62145dc624f7471471d5126"


def run(*argv, check=True, env=None):
    p = subprocess.run(argv, text=True, capture_output=True, env=env)
    if check and p.returncode:
        raise RuntimeError(f"{argv}: {p.stderr or p.stdout}")
    return {"status": p.returncode, "stdout": p.stdout, "stderr": p.stderr}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def deps(path):
    return [s.strip().split(" (", 1)[0] for s in run("otool", "-L", str(path))["stdout"].splitlines()[1:]]


def bundle_macho(seed, bin_dir, lib_dir):
    pending = list(seed)
    visited = set()
    while pending:
        current = pending.pop()
        if current.name in visited:
            continue
        visited.add(current.name)
        is_lib = current.parent == lib_dir
        if is_lib:
            run("install_name_tool", "-id", f"@loader_path/{current.name}", str(current))
        for dep in deps(current):
            if dep.startswith(("/System/Library/", "/usr/lib/", "@loader_path/")):
                continue
            if dep.startswith("/opt/local/lib/") or dep.startswith("@rpath/"):
                source = Path(dep) if dep.startswith("/") else Path("/opt/local/lib") / Path(dep).name
                if not source.exists():
                    raise RuntimeError(f"dependency missing: {dep}")
                target = lib_dir / source.name
                if not target.exists():
                    shutil.copy2(source.resolve(), target)
                new_ref = ("@loader_path/" if is_lib else "@executable_path/../lib/") + target.name
                run("install_name_tool", "-change", dep, new_ref, str(current))
                pending.append(target)
            elif dep.startswith("@executable_path/../lib/"):
                continue
            else:
                raise RuntimeError(f"unbundled dependency in {current.name}: {dep}")
        for dep in deps(current):
            if not dep.startswith(("/System/Library/", "/usr/lib/", "@loader_path/", "@executable_path/../lib/")):
                raise RuntimeError(f"unresolved dependency in {current.name}: {dep}")


if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
bin_dir = OUT / "bin"
lib_dir = OUT / "lib"
kext_dir = OUT / "Componentes/Kexts"
for d in (bin_dir, lib_dir, kext_dir):
    d.mkdir(parents=True, exist_ok=True)

radv_manifest = json.loads((RADV_IN / "manifest.json").read_text())
kext_manifest = json.loads((KEXT_IN / "manifest.json").read_text())
if radv_manifest["source_commit"] != SOURCE_SHA or kext_manifest["source_commit"] != SOURCE_SHA:
    raise RuntimeError("artifacts are not from the pinned source commit")

for name, item in radv_manifest["files"].items():
    src = RADV_IN / "lib" / name
    if sha(src) != item["sha256"]:
        raise RuntimeError(f"RADV hash mismatch: {name}")
    shutil.copy2(src, lib_dir / name)

for name in ("RedNavi.kext", "RedNaviFB.kext", "RedNaviAccel.kext", "RedNaviAccel2.kext"):
    src = KEXT_IN / name
    if not src.is_dir():
        raise RuntimeError(f"missing kext: {name}")
    shutil.copytree(src, kext_dir / name)
    run("codesign", "--verify", "--deep", str(kext_dir / name))
plugin_src = KEXT_IN / "RedNaviMTLDriver.bundle"
if not plugin_src.is_dir():
    raise RuntimeError("missing Metal plugin bundle from pinned commit")
plugin_dst = OUT / "Componentes/RedNaviMTLDriver.bundle"
shutil.copytree(plugin_src, plugin_dst)
run("codesign", "--verify", "--deep", str(plugin_dst))
shutil.copy2(RADV_IN / "manifest.json", OUT / "Componentes/manifest-radv.json")
shutil.copy2(KEXT_IN / "manifest.json", OUT / "Componentes/manifest-kexts.json")

for name in ("vk_dispatch", "vk_draw", "vk_stress", "vk_present", "vk_swapchain"):
    shutil.copy2(ROOT / "build/hardware-bin" / name, bin_dir / name)
shutil.copy2("/opt/local/bin/vulkaninfo", bin_dir / "vulkaninfo")
shutil.copy2("/opt/local/lib/libvulkan.1.dylib", lib_dir / "libvulkan.1.dylib")

bundle_macho(list(bin_dir.iterdir()) + [lib_dir / "libvulkan.1.dylib"], bin_dir, lib_dir)

icd = {"file_format_version": "1.0.1", "ICD": {"library_path": "./libvulkan_radeon.dylib", "api_version": "1.4.0"}}
(lib_dir / "rn_icd.json").write_text(json.dumps(icd, indent=2) + "\n")

for name in ("01-Verificar.command", "02-Instalar.command", "03-Testar-Vulkan.command", "04-Restaurar.command"):
    source = ROOT / "ci/hardware-test" / name
    target = OUT / name
    shutil.copy2(source, target)
    target.chmod(0o755)
for name in ("README.md", "RECOVERY.md", "AIR-STATUS.md"):
    shutil.copy2(ROOT / "ci/hardware-test" / name, OUT / name)

files = {}
for f in sorted(OUT.rglob("*")):
    if f.is_file():
        files[str(f.relative_to(OUT)).replace("\\", "/")] = {
            "sha256": sha(f), "bytes": f.stat().st_size,
        }
        if f.suffix == ".dylib" or f.parent == bin_dir:
            info = run("file", str(f))["stdout"]
            if "x86_64" not in info:
                raise RuntimeError(f"not x86_64: {f}")
            files[str(f.relative_to(OUT)).replace("\\", "/")]["uuid"] = run("dwarfdump", "--uuid", str(f))["stdout"].strip()
            files[str(f.relative_to(OUT)).replace("\\", "/")]["otool_L"] = run("otool", "-L", str(f))["stdout"]

load = {}
for name in ("libvulkan.1.dylib", "libvulkan_radeon.dylib"):
    try:
        ctypes.CDLL(str(lib_dir / name), mode=os.RTLD_NOW | os.RTLD_LOCAL)
        load[name] = "passed"
    except OSError as exc:
        raise RuntimeError(f"runner dlopen {name}: {exc}") from exc

runner_env = os.environ.copy()
runner_env["VK_ICD_FILENAMES"] = str(lib_dir / "rn_icd.json")
runner_env["DYLD_LIBRARY_PATH"] = str(lib_dir)
vulkaninfo_test = run(str(bin_dir / "vulkaninfo"), "--summary", check=False, env=runner_env)
combined = vulkaninfo_test["stdout"] + vulkaninfo_test["stderr"]
if vulkaninfo_test["status"] < 0 or "Library not loaded" in combined or "Symbol not found" in combined or "dyld:" in combined:
    raise RuntimeError("packaged vulkaninfo could not start: " + combined)

manifest = {
    "rednavi_source_commit": SOURCE_SHA,
    "radv_mesa_commit": radv_manifest["mesa_commit"],
    "radv_patch_sha256": radv_manifest["patch_sha256"],
    "runner_system": run("sw_vers")["stdout"],
    "runner_dlopen": load,
    "runner_vulkaninfo_summary": vulkaninfo_test,
    "physical_rx7600_vulkan": "not tested",
    "metal": "not tested; AIR translator absent",
    "windowserver": "not tested",
    "tahoe_25G450_abi": "not verified",
    "installation_ready": False,
    "files": files,
}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
