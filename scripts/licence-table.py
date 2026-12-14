#!/usr/bin/env python3
"""Builds python-package-licenses.tsv from the exact wheels in requirements-macos-arm64.lock.

Each row is read from the wheel itself: its metadata (License-Expression, License, classifiers),
the licence files it carries, and the native libraries it bundles. A package whose metadata
doesn't name a licence in SPDX form gets one from the licence text inside the wheel, or, for the
few that carry none, from the OVERRIDES below, each checked against the upstream project.
No row is left blank.

    python3 -m pip download --no-deps --only-binary=:all: --platform macosx_14_0_arm64 \
        --platform macosx_11_0_arm64 --platform any --python-version 3.12 --implementation cp \
        --require-hashes -r requirements-macos-arm64.lock -d wheels/
    python3 scripts/licence-table.py wheels/            # writes python-package-licenses.tsv
    python3 scripts/licence-table.py wheels/ --check    # fails if the table is out of date
"""

import email
import hashlib
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "requirements-macos-arm64.lock"
OUT = ROOT / "python-package-licenses.tsv"
LICENCE_FILE = re.compile(r"(LICEN[CS]E|COPYING|NOTICE|AUTHORS)", re.I)

# Packages whose wheel names no SPDX licence, or carries no licence file. Checked against the
# upstream project's licence file at the same version. "basis" says where the answer came from.
OVERRIDES = {
    "comfyui-frontend-package": ("GPL-3.0-only", "upstream Comfy-Org/ComfyUI_frontend LICENSE (the wheel has no licence metadata or file)"),
    "comfy-aimdo": ("GPL-3.0-only", "licence file in the wheel (\"GNU General Public License v3.0\")"),
    "comfyui-workflow-templates-core": ("MIT", "metadata; the wheel has no licence file (upstream Comfy-Org/workflow_templates LICENSE)"),
    "comfyui-workflow-templates-json": ("MIT", "metadata; the wheel has no licence file (upstream Comfy-Org/workflow_templates LICENSE)"),
    "comfyui-workflow-templates-media-api": ("MIT", "metadata; the wheel has no licence file (upstream Comfy-Org/workflow_templates LICENSE)"),
    "comfyui-workflow-templates-media-assets-01": ("MIT", "metadata; the wheel has no licence file (upstream Comfy-Org/workflow_templates LICENSE)"),
    "comfyui-workflow-templates-media-assets-02": ("MIT", "metadata; the wheel has no licence file (upstream Comfy-Org/workflow_templates LICENSE)"),
    "comfyui-workflow-templates-media-image": ("MIT", "metadata; the wheel has no licence file (upstream Comfy-Org/workflow_templates LICENSE)"),
    "comfyui-workflow-templates-media-other": ("MIT", "metadata; the wheel has no licence file (upstream Comfy-Org/workflow_templates LICENSE)"),
    "comfyui-workflow-templates-media-video": ("MIT", "metadata; the wheel has no licence file (upstream Comfy-Org/workflow_templates LICENSE)"),
    "sentencepiece": ("Apache-2.0", "metadata; the wheel has no licence file (upstream google/sentencepiece LICENSE)"),
    "spandrel": ("MIT", "classifier; the wheel has no licence file (upstream chaiNNer-org/spandrel LICENSE)"),
    "tokenizers": ("Apache-2.0", "classifier; the wheel has no licence file (upstream huggingface/tokenizers LICENSE)"),
    "trampoline": ("MIT", "metadata; the wheel has no licence file (upstream project LICENSE)"),
    "scipy": ("BSD-3-Clause", "licence file in the wheel (metadata's License field holds a copyright line)"),
    "pyopengl": ("LicenseRef-PyOpenGL", "classifier (BSD License); the wheel carries only freeglut's and GLE's licences, not PyOpenGL's own BSD-style license.txt (upstream mcfletch/pyopengl)"),
    "av": ("BSD-3-Clause AND GPL-3.0-or-later", "PyAV itself: License-Expression BSD-3-Clause; its bundled FFmpeg build: see bundled_licences"),
}

# Native libraries bundled inside a wheel whose licence differs from the package's own.
BUNDLED = {
    "av": ("FFmpeg 9.0.2 (LGPL-3.0-or-later as built) linked with libx264 and libx265 (GPL-2.0-or-later) "
           "and LAME 3.101 (LGPL-2.0-or-later, static); with dav1d (BSD-2-Clause), Opus (BSD-3-Clause), "
           "libvpx (BSD-3-Clause), SVT-AV1 (BSD-3-Clause-Clear), libvmaf (BSD-2-Clause-Patent), libwebp "
           "(BSD-3-Clause). Because x264 and x265 are GPL, PyAV's bundled FFmpeg is distributed under "
           "GPL-3.0-or-later as a whole. See THIRD_PARTY_NOTICES.md"),
    "scipy": "GCC 13.4.0 runtime: libgfortran and libgcc_s (GPL-3.0-or-later WITH GCC-exception-3.1), libquadmath (LGPL-2.1-or-later); OpenBLAS (BSD-3-Clause)",
    "pillow": "libjpeg-turbo, libpng, libtiff, libwebp, libavif, FreeType (FTL), HarfBuzz, Little CMS, OpenJPEG, XZ (liblzma), Brotli, zlib-ng, libxcb, libXau: notices in the wheel's LICENSE",
    "torch": "LLVM OpenMP runtime libomp (Apache-2.0 WITH LLVM-exception OR MIT)",
    "torchaudio": "LLVM libc++ (Apache-2.0 WITH LLVM-exception)",
    "torchvision": "LLVM libc++ (Apache-2.0 WITH LLVM-exception), libjpeg-turbo, libpng, libwebp, zlib",
    "comfy-angle": "ANGLE libEGL and libGLESv2 (BSD-3-Clause; Chromium credits in the wheel)",
}

SPDXISH = re.compile(r"^[A-Za-z0-9.\-+]+( (AND|OR|WITH) [A-Za-z0-9.\-+()]+)*$")
CLASSIFIERS = {
    "MIT License": "MIT", "BSD License": None, "Apache Software License": "Apache-2.0",
    "Python Software Foundation License": "PSF-2.0", "ISC License (ISCL)": "ISC",
    "Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
}
FIELD = {"Apache 2.0": "Apache-2.0", "Apache 2.0 License": "Apache-2.0", "BSD": None, "ISC License": "ISC"}


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def from_text(text):
    t = text[:6000]
    if "GNU GENERAL PUBLIC LICENSE" in t and "Version 3" in t:
        return "GPL-3.0-only"
    if "Apache License" in t and "Version 2.0" in t:
        return "Apache-2.0"
    if "Permission is hereby granted, free of charge" in t:
        return "MIT"
    if "Redistribution and use in source and binary forms" in t:
        return "BSD-3-Clause" if re.search(r"Neither the name|names of (its|the) contributors", t) else "BSD-2-Clause"
    if "Mozilla Public License" in t:
        return "MPL-2.0"
    return None


def row(wheel):
    z = zipfile.ZipFile(wheel)
    meta_name = next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))
    md = email.message_from_bytes(z.read(meta_name))
    name, version = md["Name"], md["Version"]
    files = sorted(n for n in z.namelist() if LICENCE_FILE.search(n.split("/")[-1]) and not n.endswith((".py", ".pyc")))
    libs = sorted({n.split("/")[-1] for n in z.namelist() if n.endswith(".dylib")})
    expr = (md.get("License-Expression") or "").strip()
    field = (md.get("License") or "").strip().splitlines()[0].strip() if md.get("License") else ""
    classes = [c.split("::")[-1].strip() for c in (md.get_all("Classifier") or []) if c.startswith("License")]
    key = norm(name)
    if key in OVERRIDES:
        licence, basis = OVERRIDES[key]
    elif expr:
        licence, basis = expr, "License-Expression"
    elif field and (field in FIELD or SPDXISH.match(field)) and FIELD.get(field, field):
        licence, basis = FIELD.get(field, field), "License field"
    else:
        guess = next((CLASSIFIERS[c] for c in classes if CLASSIFIERS.get(c)), None)
        text = next((from_text(z.read(f).decode("utf-8", "replace")) for f in files if from_text(z.read(f).decode("utf-8", "replace"))), None)
        if text:
            licence, basis = text, "licence file in the wheel"
        elif guess:
            licence, basis = guess, "classifier"
        else:
            licence, basis = "", ""
    if key == "tqdm":
        basis = "License field (MPL-2.0 AND MIT)"
    if not licence:
        raise SystemExit(f"{name} {version}: no licence found; add it to OVERRIDES after checking upstream")
    bundled = BUNDLED.get(key, "")
    return [name, version, licence, basis, str(len(files)), ", ".join(libs), bundled]


def main():
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    wheels = Path(sys.argv[1])
    lock = {}
    for line in LOCK.read_text().splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)==(\S+)((?:\s+--hash=sha256:[0-9a-f]+)+)", line)
        if m:
            lock[norm(m.group(1))] = (m.group(2), set(re.findall(r"sha256:([0-9a-f]+)", m.group(3))))
    rows = []
    for w in sorted(wheels.glob("*.whl"), key=lambda p: p.name.lower()):
        key = norm(w.name.split("-")[0])
        if key not in lock:
            continue
        digest = hashlib.sha256(w.read_bytes()).hexdigest()
        if digest not in lock[key][1]:
            raise SystemExit(f"{w.name}: SHA-256 {digest} isn't in the lock")
        rows.append(row(w))
    if len(rows) != len(lock):
        have = {norm(r[0]) for r in rows}
        raise SystemExit("wheels missing for: " + ", ".join(sorted(set(lock) - have)))
    head = ["name", "version", "licence", "basis", "licence_files_in_wheel", "bundled_native_libraries", "bundled_licences"]
    text = "\t".join(head) + "\n" + "".join("\t".join(r) + "\n" for r in sorted(rows, key=lambda r: r[0].lower()))
    if "--check" in sys.argv:
        if OUT.read_text() != text:
            print("python-package-licenses.tsv is out of date", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.name}: {len(rows)} packages, none blank")
    return 0


if __name__ == "__main__":
    sys.exit(main())
