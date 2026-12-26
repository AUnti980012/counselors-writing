"""生成单层 ZIP。构建时解析导入和资源名，安装时不需要还原源码目录。"""
import ast
import gzip
import posixpath
import re
import subprocess
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "distribution" / "counselors-writing.zip"
LIMIT = 3_000_000
VIEW = "viewer.html.gz"
UI = ROOT / "visualization/rhinelab"
EXTRA = {
    "viewer-LICENSE.txt": "LICENSE",
    "PR15-ATTRIBUTION.md": "PR15-ATTRIBUTION.md",
    "three-LICENSE.txt": "node_modules/three/LICENSE",
    "draco-Apache-2.0.txt": "public/licenses/draco-Apache-2.0.txt",
    "rolling-number.txt": "public/licenses/rolling-number.txt",
    "boot-lettering-notice.txt": "public/assets/boot-lettering-notice.txt",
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
        return path.endswith(".py") and not path.endswith("/__init__.py")
    return path.startswith("data/schemas/") and path.endswith(".schema.json")


def flat_name(path):
    p = PurePosixPath(path)
    if path.startswith("scripts/core/"):
        return "cw_core_" + p.name
    if path.startswith("scripts/tests/fixtures/"):
        return f"fixture-{p.parent.name}-{p.name}"
    if path == "commands/README.md":
        return "command-index.md"
    return p.name


def flat_python(source, path):
    """仅转换真正的导入语句，保留原注释、相对顺序及局部导入。"""
    tree = ast.parse(source, path)
    lines = source.splitlines(keepends=True)
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        index = node.lineno - 1
        if isinstance(node, ast.ImportFrom) and node.module == "core":
            imports = [f"cw_core_{alias.name} as {alias.asname or alias.name}" for alias in node.names]
            lines[index] = " " * node.col_offset + "import " + ", ".join(imports) + "\n"
            for i in range(index+1, node.end_lineno):
                lines[i] = ""
        else:
            lines[index] = re.sub(r'\b(from|import) core\.', r'\1 cw_core_', lines[index])
            lines[index] = lines[index].replace("from tests.", "from ")
    if path.startswith("scripts/legacy/") or path.count("/") == 1:
        # 入口在导入本地模块前禁用字节码写入，避免生成 __pycache__。
        first = next(n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))
                     and getattr(n, "module", "") != "__future__")
        lines.insert(first.lineno - 1, "import sys as _sys\n_sys.dont_write_bytecode = True\n")
    result = "".join(lines)
    compile(result, path, "exec")
    return result


def flat_document(text, path, names):
    """解析相对链接和操作说明中的路径；保留外部链接及用户资料目录。"""
    def link(match):
        ref, _, anchor = match[1].partition("#")
        if not ref or ":" in ref:
            return match[0]
        target = posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))
        if target not in names:
            raise ValueError(f"{path} 引用了未打包的文件 {target}")
        return "](" + names[target] + ("#" + anchor if anchor else "") + ")"

    if path.endswith(".md"):
        text = re.sub(r'\]\(([^)]+)\)', link, text)
    for old, new in names.items():
        if old != new:
            text = text.replace(old, new)
    return text.replace("data/schemas/*.json", "*.schema.json").replace("references/*.md", "方法文档")


def source_names():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode("utf-8")
    return {path: flat_name(path) for path in tracked.split("\0") if allowed(path)}


def converted(path, names):
    raw = (ROOT / path).read_bytes()
    if path.endswith(".md"):
        return flat_document(raw.decode(), path, names).encode()
    if path.endswith(".py"):
        source = flat_python(raw.decode(), path)
        if path in ("scripts/core/commands.py", "scripts/kb.py"):
            source = flat_document(source, path, names)
        if path == "scripts/kb.py":
            source = source.replace("scripts/core/schema.py", "cw_core_schema.py")
        return source.encode()
    return raw


def check_names(names):
    seen = set()
    for name in names:
        if not name or re.search(r'[/\\:]', name) or name.startswith(".") or name.casefold() in seen:
            raise ValueError(f"不允许子目录、隐藏文件或重名：{name}")
        seen.add(name.casefold())


def package_bytes():
    names = source_names()
    check_names([*names.values(), *EXTRA, VIEW])
    contents = {name: converted(path, names) for path, name in names.items()}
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
    print(f"根目录 {len(contents)} 个文件，上传包 {buf.tell()} 字节，解压后 {size} 字节")
    if max(buf.tell(), size) >= LIMIT:
        raise ValueError("上传包和安装体积均须小于 3 MB")
    return buf.getvalue()


if __name__ == "__main__":
    result = package_bytes()
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(result)
    print(DEST.name)
