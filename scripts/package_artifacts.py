import hashlib
import os
import zipfile
from pathlib import Path

OUT_DIR = Path("artifacts")
OUT_DIR.mkdir(parents=True, exist_ok=True)

EXCLUDE_PARTS = {".git", ".venv", "__pycache__", ".pytest_cache", "artifacts", ".kube"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".kubeconfig"}


def should_include(p: Path) -> bool:
    if any(part in EXCLUDE_PARTS for part in p.parts):
        return False
    if p.suffix in EXCLUDE_EXTS:
        return False
    return p.is_file()


def make_zip(zip_name: str, roots: list[str]) -> dict:
    zpath = OUT_DIR / zip_name
    count = 0
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for r in roots:
            rp = Path(r)
            if rp.is_file() and should_include(rp):
                zf.write(rp, rp.as_posix())
                count += 1
            elif rp.is_dir():
                for f in sorted(rp.rglob("*")):
                    if should_include(f):
                        zf.write(f, f.as_posix())
                        count += 1
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    size_mb = round(zpath.stat().st_size / (1024 * 1024), 3)
    return {"archive": zpath.as_posix(), "files": count, "size_mb": size_mb, "sha256": sha}


def main():
    manifests = [
        make_zip("TemporalGuard_Core_Artifact.zip", ["README.md", "pyproject.toml", "src", "tests", "scenarios", "scripts", "docs"]),
        make_zip("TemporalGuard_Experimental_Evidence.zip", ["experiments", "reports"]),
        make_zip("TemporalGuard_Paper_Support.zip", ["paper_support", "research"]),
    ]
    sums = [f"{m['sha256']}  {m['archive']} ({m['files']} files, {m['size_mb']} MB)" for m in manifests]
    (OUT_DIR / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    for s in sums:
        print(s)


if __name__ == "__main__":
    main()
