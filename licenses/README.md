# Licence texts

Texts the runtime's components need but whose wheels don't carry. See `../THIRD_PARTY_NOTICES.md` for which component uses which.

| File | For | Taken from |
| --- | --- | --- |
| `GPL-3.0.txt`, `GPL-2.0.txt`, `LGPL-3.0.txt`, `LGPL-2.1.txt` | comfyui_frontend_package (GPL-3.0); PyAV's FFmpeg build with x264, x265 (GPL-2.0-or-later) and LAME (LGPL); SciPy's libquadmath (LGPL-2.1) | FFmpeg 9.0.2's `COPYING.*` files |
| `Apache-2.0.txt` | sentencepiece 0.2.3 (and its bundled libsais), tokenizers 0.23.3 | tokenizers 0.23.3 source on PyPI |
| `MIT-comfy-org-workflow-templates.txt` | the 8 comfyui-workflow-templates-* packages | comfyui_workflow_templates 0.11.97 source on PyPI |
| `PyOpenGL.txt` | PyOpenGL 3.1.10 | PyOpenGL 3.1.10 source on PyPI |
| `BSD-2-Clause-darts-clone.txt`, `BSD-2-Clause-rapidhash.txt` | libraries compiled into sentencepiece 0.2.3 | sentencepiece 0.2.3 source on PyPI |

spandrel 0.4.2 and trampoline 0.1.2 (MIT) ship neither a licence file in their wheel nor a source release on PyPI with one. Their upstream licence files are collected into the sources release (`sources/r1.json`) and into the runtime's `NOTICES/` from r2.
