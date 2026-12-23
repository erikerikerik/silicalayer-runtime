#!/usr/bin/env python3
"""Collects the corresponding source for a runtime release, as listed in sources/<release>.json.

    python3 scripts/fetch-sources.py sources/r1.json out/

Writes every archive into out/, then SHA256SUMS and SOURCES.md (what each file is, where it came
from, its SHA-256). Run by .github/workflows/corresponding-source.yml, which attaches out/ to a
separate "-sources" release. The binary release itself is never changed.

For PyAV's FFmpeg, the library list comes from the pinned pyav-ffmpeg tag's scripts/pkg.py, so
the sources match what that tag built: FFmpeg, x264, x265, LAME and the other codec libraries.
"""

import hashlib
import io
import json
import re
import sys
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

UA = {"User-Agent": "silicalayer-runtime corresponding-source collector"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def first(urls):
    errors = []
    for u in urls:
        try:
            return u, get(u)
        except Exception as e:  # noqa: BLE001 - try the next mirror, report all at the end
            errors.append(f"{u}: {e}")
    raise SystemExit("could not download any of:\n  " + "\n  ".join(errors))


def git_archive(r):
    """The archive GitHub served for a tag, made again from the tagged commit: same folder name, same gzip.

    A repository rename changes the folder name inside GitHub's tag archive, and so its SHA-256, while the
    code stays the same. The saved file must still match the SHA-256 the builders recorded."""
    with tempfile.TemporaryDirectory() as d:
        git = ["git", "-C", d]
        subprocess.run(["git", "init", "-q", d], check=True)
        subprocess.run(git + ["fetch", "-q", "--depth=1", r["repo"], r["commit"]], check=True)
        tar = subprocess.run(git + ["archive", "--format=tar", f"--prefix={r['prefix']}", r["commit"]], check=True, capture_output=True).stdout
    return subprocess.run(["gzip", "-n", "-6"], input=tar, check=True, capture_output=True).stdout


def pypi_sdist(name, version):
    meta = json.loads(get(f"https://pypi.org/pypi/{name}/{version}/json"))
    sd = [u for u in meta["urls"] if u["packagetype"] == "sdist"]
    if not sd:
        raise SystemExit(f"{name} {version} has no source distribution on PyPI")
    return sd[0]["url"], get(sd[0]["url"]), sd[0]["digests"]["sha256"]


def pkg_libraries(archive, wanted):
    """(name, url, sha256 or None) for each library in pyav-ffmpeg's scripts/pkg.py."""
    with tarfile.open(fileobj=io.BytesIO(archive)) as t:
        member = next(m for m in t.getmembers() if m.name.endswith("scripts/pkg.py"))
        text = t.extractfile(member).read().decode()
    found = []
    for block in text.split("Package(")[1:]:
        block = block.split("\n)", 1)[0]
        name = re.search(r'name\s*=\s*"([^"]+)"', block)
        url = re.search(r'source_url\s*=\s*\(?\s*"([^"]+)"', block)
        sha = re.search(r'sha256\s*=\s*"([0-9a-f]{64})"', block)
        if name and url:
            found.append((name.group(1), url.group(1), sha.group(1) if sha else None))
    keep = [f for f in found if any(w in f[0].lower().replace("-", "") for w in wanted)]
    return keep, text


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rows = []

    def save(fname, data, name, origin, expected=None):
        digest = hashlib.sha256(data).hexdigest()
        if expected and digest != expected:
            raise SystemExit(f"{fname}: SHA-256 {digest}, expected {expected}")
        (out / fname).write_bytes(data)
        rows.append((fname, digest, len(data), name, origin))
        print(f"{fname}  {len(data):>12,}  {digest}")

    for item in spec["items"]:
        if "pypi_sdist" in item:
            url, data, sha = pypi_sdist(*item["pypi_sdist"])
            save(item["file"], data, item["name"], url, item.get("sha256") or sha)
        elif "subtree_of" in item:
            url, data = first(item["subtree_of"]["urls"])
            buf = io.BytesIO()
            with tarfile.open(fileobj=io.BytesIO(data)) as src, tarfile.open(fileobj=buf, mode="w:gz") as dst:
                prefixes = item["subtree_of"]["paths"]
                for m in src.getmembers():
                    if any(m.name == p or m.name.startswith(p + "/") for p in prefixes):
                        dst.addfile(m, src.extractfile(m) if m.isfile() else None)
            save(item["file"], buf.getvalue(), item["name"], f"{url} (only {', '.join(prefixes)})")
        else:
            url, data = first(item["urls"])
            save(item["file"], data, item["name"], url, item.get("sha256"))
            if "libraries_from" in item:
                libs, pkg_text = pkg_libraries(data, item["libraries"])
                (out / "pyav-ffmpeg-pkg.py.txt").write_text(pkg_text)
                names = " ".join(n for n, _, _ in libs).lower().replace("-", "")
                missing = [r for r in item["required"] if r not in names]
                if missing:
                    raise SystemExit("pyav-ffmpeg pkg.py has no entry for: " + ", ".join(missing))
                for name, lurl, lsha in libs:
                    fname = "ffmpeg-libs--" + lurl.rstrip("/").split("/")[-1]
                    what = f"{name}, as built into PyAV 19.0.2's FFmpeg by pyav-ffmpeg 9.0.2-1"
                    rebuild = item.get("rebuild", {}).get(name)
                    if rebuild:
                        ldata = git_archive(rebuild)
                        what += f"; rebuilt from {rebuild['repo']} commit {rebuild['commit']}, because {rebuild['why']}"
                    else:
                        _, ldata = first([lurl])
                    save(fname, ldata, what, lurl, lsha)

    sums = "".join(f"{d}  {f}\n" for f, d, _, _, _ in rows)
    (out / "SHA256SUMS").write_text(sums)
    md = [f"# Corresponding source for {spec['release']}", "", spec["note"], "",
          "| File | What it is | Where it came from | Bytes | SHA-256 |", "| --- | --- | --- | ---: | --- |"]
    md += [f"| `{f}` | {n} | <{o}> | {b:,} | `{d}` |" for f, d, b, n, o in rows]
    md += ["", "`pyav-ffmpeg-pkg.py.txt` is the library list (versions and download addresses) from the pyav-ffmpeg tag that built PyAV's FFmpeg.",
           "", "Questions or a copy on physical media: support@silicalayer.ai."]
    (out / "SOURCES.md").write_text("\n".join(md) + "\n")
    print(f"{len(rows)} files")


if __name__ == "__main__":
    main()
