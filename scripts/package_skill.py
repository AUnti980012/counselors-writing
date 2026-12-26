"""生成只含写作指引和许可证的上传包，不读取本地案例、索引或缓存。"""
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "distribution" / "counselors-writing.zip"
LIMIT = 3_000_000


def package_bytes(root=ROOT):
    text = (root / "SKILL.md").read_text(encoding="utf-8")
    marker = "<!-- repository-only -->"
    if text.count(marker) != 1:
        raise ValueError("请检查 SKILL.md 的完整仓库分界标记")
    guide, _ = text.split(marker)
    files = {"SKILL.md": (guide.rstrip() + "\n").encode("utf-8"),
             "LICENSE": (root / "LICENSE").read_text(encoding="utf-8").encode("utf-8")}
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, data in files.items():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)
    if max(buf.tell(), sum(map(len, files.values()))) >= LIMIT:
        raise ValueError("打包前后体积均须小于 3 MB")
    return buf.getvalue()


if __name__ == "__main__":
    result = package_bytes()
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(result)
    print(f"{DEST.name} · {len(result)} 字节")
