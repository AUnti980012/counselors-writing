"""跨设备迁移。本地生成资料包；只恢复至新目录，绝不覆盖现有资料。"""
import argparse
from pathlib import Path
import shutil
import sqlite3
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from core.paths import DATA_DIR

FOLDERS = ("drafts", "knowledge", "registry", "artifacts", "case_library")


def export_library(target, data=DATA_DIR):
    if not (data / "index.db").is_file():
        raise ValueError("未找到已初始化的本地库。")
    with tempfile.TemporaryDirectory() as temp:
        snapshot = Path(temp) / "index.db"
        src = sqlite3.connect(data / "index.db")
        dest = sqlite3.connect(snapshot)
        try:
            src.backup(dest)
        finally:
            dest.close()
            src.close()
        with ZipFile(target, "x", compression=ZIP_DEFLATED) as out:
            out.write(snapshot, "index.db")
            for folder in FOLDERS:
                for file in sorted((data / folder).rglob("*")):
                    if (file.is_file() and not file.is_symlink() and data.resolve() in file.resolve().parents
                            and ".tmp-" not in file.name and file.name != "seed.json"):
                        out.write(file, file.relative_to(data).as_posix())


def restore_library(archive, data=DATA_DIR):
    if data.exists():
        raise FileExistsError(f"目标已存在，未覆盖。请使用新的 CW_HOME：{data}")
    data.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=data.parent) as temp, ZipFile(archive) as inp:
        dest = Path(temp) / "data"
        for name in inp.namelist():
            parts = name.split("/")
            if ("\\" in name or ":" in name or any(p in ("", ".", "..") for p in parts)
                    or (name != "index.db" and parts[0] not in FOLDERS)):
                raise ValueError("资料包结构不符合要求")
            file = dest.joinpath(*parts)
            file.parent.mkdir(parents=True, exist_ok=True)
            with inp.open(name) as f, file.open("xb") as out:
                shutil.copyfileobj(f, out)
        if not (dest / "index.db").is_file():
            raise ValueError("资料包缺少索引")
        db = sqlite3.connect(dest / "index.db")
        try:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("索引检查失败")
            db.execute("SELECT 1 FROM cases LIMIT 1")
        finally:
            db.close()
        dest.rename(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="迁移个人资料，只处理自己导出的备份")
    parser.add_argument("action", choices=("export", "restore"))
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if args.action == "export":
        export_library(args.archive)
        print("本地资料包包含私有材料，请妥善保管：", args.archive.resolve())
    else:
        restore_library(args.archive)
        print("恢复完成：", DATA_DIR)
