# Third-party notices

The release archive is an aggregate. Each component keeps its own copyright and licence; the repository's MIT licence applies only to the build recipe and metadata authored here.

Last reviewed December 14, 2026, against the exact wheels in `requirements-macos-arm64.lock` (each checked by SHA-256). What changed is listed at the end.

## Where the source is

- **ComfyUI:** its exact source archive is attached to each runtime release, next to the binary.
- **Every other GPL or LGPL part of release r1** (the ComfyUI frontend, comfy-aimdo, the embedded docs, the FFmpeg build inside PyAV with x264, x265 and LAME, and GCC's libquadmath inside SciPy), and the scripts that built them: the separate release `comfyui-0.43.0-macos-arm64-r1-sources`, made by `.github/workflows/corresponding-source.yml` from the list in `sources/r1.json`. Its `SOURCES.md` says what each file is, where it came from and its SHA-256. r1 itself is not changed.
- On request, free of charge: support@silicalayer.ai. This offer stands for at least three years after the last download of a release.

## ComfyUI

- Version: 0.43.0
- Commit: `426f5eea52a7ece1dd599fff4cb6cd1f352ddd24`
- Source: <https://github.com/Comfy-Org/ComfyUI/tree/426f5eea52a7ece1dd599fff4cb6cd1f352ddd24>
- Licence: GNU GPL version 3
- Licence in the runtime: `ComfyUI/LICENSE`

The corresponding unmodified source archive is attached to the same GitHub release as the binary runtime archive.

## Python standalone distribution

- CPython: 3.12.14
- Build: Astral `python-build-standalone` release `20260901`, `aarch64-apple-darwin-install_only`
- Project: <https://github.com/astral-sh/python-build-standalone>
- Release: <https://github.com/astral-sh/python-build-standalone/releases/tag/20260901>

Python and the libraries incorporated by that distribution carry multiple licences. Their upstream licence texts are retained inside `python/lib/python3.12/LICENSE.txt` and the distribution. Astral documents the distribution's licensing metadata and included licence texts in its project documentation.

## Python packages

85 packages. Exact versions and wheel hashes are in `requirements-macos-arm64.lock`. `python-package-licenses.tsv` gives each package's licence, where that answer came from, how many licence files its wheel carries, and the native libraries it bundles. `scripts/licence-table.py` rebuilds it from the wheels themselves, and `--check` fails when it's stale. Licence files stay in each installed `.dist-info` directory.

Licences outside SilicaLayer's normal source-dependency allowlist: GPL-3.0, LGPL (inside PyAV and SciPy), MPL-2.0 and PSF-2.0. This runtime distribution has an explicit project-owner exception; it does not broaden the allowlist for application source dependencies.

### GPL-3.0 packages

| Package | Version | Licence | Notes |
| --- | --- | --- | --- |
| comfyui_frontend_package | 1.57.4 | GPL-3.0-only | Built web files. The wheel has no licence file or licence metadata; the licence is upstream's (Comfy-Org/ComfyUI_frontend). Its text is in `licenses/GPL-3.0.txt` |
| comfy-aimdo | 0.6.0 | GPL-3.0-only | Licence file in the wheel |
| comfyui-embedded-docs | 0.5.15 | GPL-3.0 | Licence file in the wheel |

### FFmpeg inside PyAV (av 19.0.2)

PyAV itself is BSD-3-Clause. Its macOS arm64 wheel bundles a shared FFmpeg build made by pyav-ffmpeg tag `9.0.2-1` (named in PyAV 19.0.2's `scripts/ffmpeg-latest.json`). What we read from the libraries in our copy:

- **FFmpeg 9.0.2.** Each library reports `LGPL version 3 or later`. Configure line: `--enable-version3 --enable-libdav1d --enable-libmp3lame --enable-libopus --enable-libsvtav1 --enable-libvmaf --enable-libvpx --enable-libwebp --enable-zlib --enable-libx265 --enable-libx264 --enable-videotoolbox --enable-audiotoolbox` (and `--disable-` options for programs, docs and unused parts).
- **libavcodec links libx264 (core 165) and libx265 4.3+1-e9b8812**, both GPL-2.0-or-later. FFmpeg is LGPL-3.0-or-later as built, but linked with them the combination can only be distributed under the GPL. **We therefore distribute PyAV's bundled FFmpeg under GPL-3.0-or-later as a whole.**
- **LAME 3.101** (libmp3lame), LGPL-2.0-or-later, linked into libavcodec.
- Permissive: dav1d 1.5.4 (BSD-2-Clause), Opus 1.6.1 (BSD-3-Clause), libvpx 1.17.0 (BSD-3-Clause), SVT-AV1 4.2.0 (BSD-3-Clause-Clear, with the Alliance for Open Media patent licence), libvmaf 3.2.0 (BSD-2-Clause-Patent), libwebp (BSD-3-Clause).
- The wheel carries only PyAV's own licence. The texts for the rest are in `licenses/` (GPL-3.0, GPL-2.0, LGPL-3.0, LGPL-2.1) and in each library's source in the sources release.
- Source: FFmpeg, x264, x265, LAME, the other libraries and pyav-ffmpeg's build scripts are in the sources release.

### Native libraries in other wheels

| Wheel | Bundled | Licence |
| --- | --- | --- |
| scipy 1.18.1 | GCC 13.4.0 runtime: libgfortran, libgcc_s | GPL-3.0-or-later WITH GCC-exception-3.1 (the exception means no source obligation) |
| scipy 1.18.1 | libquadmath (GCC 13.4.0) | LGPL-2.1-or-later. Source: GCC 13.4.0's `libquadmath` in the sources release. SciPy's macOS toolchain uses the Apple Silicon port of GCC 13.4.0; libquadmath is the same code |
| scipy 1.18.1 | OpenBLAS | BSD-3-Clause. Notices in SciPy's `LICENSE.txt` |
| pillow 13.0.0 | libjpeg-turbo, libpng, libtiff, libwebp, libavif, FreeType, HarfBuzz, Little CMS, OpenJPEG, XZ, Brotli, zlib-ng, libxcb, libXau | Permissive (FreeType under its FTL). Notices in Pillow's `LICENSE` |
| torch 2.12.1 | LLVM OpenMP (libomp) | Apache-2.0 WITH LLVM-exception or MIT. Notices in PyTorch's `NOTICE` |
| torchaudio 2.11.0, torchvision 0.27.1 | LLVM libc++; torchvision also libjpeg-turbo, libpng, libwebp, zlib | Apache-2.0 WITH LLVM-exception; permissive |
| comfy-angle 0.1.1 | ANGLE libEGL, libGLESv2 | BSD-3-Clause; Chromium credits in the wheel |

### Packages whose wheel has no licence file

The licence is permissive and allows redistribution, but asks for its text to go with copies. The wheels don't carry it, so `licenses/` does:

| Package | Licence | Text |
| --- | --- | --- |
| comfyui-workflow-templates-* (8 packages) | MIT | `licenses/MIT-comfy-org-workflow-templates.txt` |
| spandrel 0.4.2 | MIT | Upstream `LICENSE`, in the sources release as `LICENSE-spandrel.txt` |
| trampoline 0.1.2 | MIT | Upstream `LICENSE`, in the sources release as `LICENSE-trampoline.txt` |
| sentencepiece 0.2.3, tokenizers 0.23.3 | Apache-2.0 | `licenses/Apache-2.0.txt`; sentencepiece also compiles in darts-clone and rapidhash (BSD-2-Clause): `licenses/BSD-2-Clause-*.txt` |
| PyOpenGL 3.1.10 | BSD-style PyOpenGL licence | `licenses/PyOpenGL.txt` |

From release r2, the runtime archive carries `NOTICES/` with this file, the licence table and `licenses/`.

## Model weights

No model weight is included in this runtime repository or runtime archive.

## Changes

- **December 14, 2026.** Licence table rebuilt from the wheels, with no blank rows (`scripts/licence-table.py`). Recorded the FFmpeg build inside PyAV: FFmpeg 9.0.2 with x264 and x265, so GPL as distributed. Recorded the GCC runtime in SciPy (libquadmath, LGPL-2.1). Added the licence texts that wheels leave out (`licenses/`). Added the corresponding-source list for r1 (`sources/r1.json`) and the workflow that attaches it as its own release. The build now copies these notices into the runtime (from r2).
- **November 11, 2026.** Release r1.
