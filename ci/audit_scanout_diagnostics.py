#!/usr/bin/env python3
"""Static guard for the diagnostic-only ordered-inherit scanout instrumentation."""
from pathlib import Path

source = Path("RedNaviAccel2/kern_accel2.cpp").read_text(encoding="utf-8")
required = [
    'pipe newDisplayPipe: enter',
    'pipe createDisplayPipe: enter',
    'pipe createDisplayPipe: family returned pipe',
    'pipe createDisplayPipe: family returned null',
    'pipe createDisplayPipe: framebuffer association accepted',
    'scanout initFramebufferResource: enter',
    'scanout initFramebufferResource: invalid provider properties',
    'scanout initFramebufferResource: ordered gate rejected',
    'scanout initFramebufferResource: allocation failed',
    'scanout initFramebufferResource: resource prepared',
    'scanout segment #%u',
    'display-resource-layout-length',
    'display-resource-layout-phys',
]
missing = [item for item in required if item not in source]
if missing:
    raise SystemExit("missing diagnostic markers: " + ", ".join(missing))

# init() is void in the SDK declaration. Record the return boundary and the
# before/after layout without creating a new success/failure branch.
if 'm->init(static_cast<IOGraphicsAccelerator2 *>(gSelf), nullptr, res, bytes, nullptr);' not in source:
    raise SystemExit("scanout init call is missing")
if 'display-resource-init-returned' not in source:
    raise SystemExit("scanout init return-boundary property is missing")
if 'if (!initOK)' in source or 'if (initOK)' in source:
    raise SystemExit("diagnostic unexpectedly added an init-result gate")

# Guard that the production return/offset calculations remain represented.
for fragment in [
    'if (offset >= total)',
    'return result;',
    '*reinterpret_cast<uint64_t *>(b + 0x40) = bytes;',
    '*reinterpret_cast<uint64_t *>(b + 0xc8) = phys;',
    'return reinterpret_cast<long>(m);',
    'IOGraphicsAccelerator2::createDisplayPipe(fb, index)',
]:
    if fragment not in source:
        raise SystemExit("functional contract fragment missing: " + fragment)

print("PASS: ordered pipe and scanout diagnostics present")
print("PASS: init call return boundary is observed without a behavior gate")
print("PASS: existing scanout range and family-delegation operations remain present")

fb_source = Path("RedNaviFB/kern_fb.cpp").read_text(encoding="utf-8")
if "mode-info rejected id=%u count=%u current=%u alias=%u" not in fb_source:
    raise SystemExit("framebuffer mode rejection diagnostic missing")
print("PASS: framebuffer mode rejection diagnostic present")
