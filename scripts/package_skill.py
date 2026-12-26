"""从受版本控制的源码和无用户数据的查看器模板生成上传包。"""
import gzip
import subprocess
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "distribution" / "counselors-writing.zip"
LIMIT = 3_000_000
VIEW = "visualization/portable/viewer.html.gz"
UI = ROOT / "visualization/rhinelab"
EXTRA = {
    "visualization/portable/LICENSE": "LICENSE",
    "visualization/portable/PR15-ATTRIBUTION.md": "PR15-ATTRIBUTION.md",
    "visualization/portable/three-LICENSE.txt": "node_modules/three/LICENSE",
    "visualization/portable/draco-Apache-2.0.txt": "public/licenses/draco-Apache-2.0.txt",
    "visualization/portable/rolling-number.txt": "public/licenses/rolling-number.txt",
    "visualization/portable/boot-lettering-notice.txt": "public/assets/boot-lettering-notice.txt",
}


def allowed(path):
    if path in ("SKILL.md", "LICENSE", "使用说明.md", "data/knowledge/styles/seed.json"):
        return True
    if path in ("scripts/package_skill.py", "scripts/tests/test_skill_package.py"):
        return False
    if path.startswith(("commands/", "references/", "assets/", "docs/user/", "docs/integration/")):
        return path.endswith(".md")
    if path.startswith("scripts/tests/fixtures/"):
        return path.endswith((".json", ".jsonl"))
    if path.startswith("scripts/"):
        return path.endswith(".py")
    return path.startswith("data/schemas/") and path.endswith(".schema.json")


def package_bytes():
    listing = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode("utf-8")
    contents = {name: (ROOT / name).read_bytes() for name in listing.split("\0") if allowed(name)}
    contents.update({name: (UI / path).read_bytes() for name, path in EXTRA.items()})
    template = (UI / "dist/portable/viewer.html.gz").read_bytes()
    if gzip.decompress(template).count(b"__CW_LOCAL_DATA__") != 1:
        raise ValueError("必须使用空白查看器模板")
    contents[VIEW] = template
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, data in sorted(contents.items()):
            info = ZipInfo(name, (2026, 12, 26, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    size = sum(map(len, contents.values()))
    print(f"上传包 {buf.tell()} 字节，解压后 {size} 字节")
    if max(buf.tell(), size) >= LIMIT:
        raise ValueError("上传包和安装体积均须小于 3 MB")
    return buf.getvalue()


if __name__ == "__main__":
    result = package_bytes()
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(result)
