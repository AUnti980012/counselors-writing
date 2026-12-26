"""默认只探测；用户启用本地功能时初始化。如需下载，显式指定 --install。"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

from core.encoding import reconfigure_utf8
from core.paths import USER_ROOT, SCRIPTS_DIR

reconfigure_utf8()


def main():
    parser = argparse.ArgumentParser(description="准备本机案例库和审核功能")
    parser.add_argument("--prepare", action="store_true", help="依赖就绪时初始化索引")
    parser.add_argument("--install", action="store_true", help="允许为独立环境下载缺少的依赖")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        print("需要 Python 3.10 或更高版本。仍可在对话里写稿。")
        return 3
    try:
        import pydantic
        ready = pydantic.VERSION.split(".")[0] == "2"
    except ImportError:
        ready = False
    if not ready:
        env = USER_ROOT / ".venv"
        exe = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if args.install:
            import venv
            if not exe.is_file():
                venv.create(env, with_pip=True)
            if subprocess.call([str(exe), "-m", "pip", "install", "pydantic>=2,<3"]):
                return 3
        if exe.is_file() and Path(sys.executable).absolute() != exe.absolute():
            return subprocess.call([str(exe), __file__] + (["--prepare"] if args.prepare else []))
        print("ready: False\n缺少 pydantic 2。可继续对话写作。需要本地功能时，经同意用 --prepare --install 安装到独立环境。")
        return 3
    print(f"ready: True\npython: {sys.executable}\npydantic: {pydantic.VERSION}\ndata_root: {USER_ROOT}", flush=True)
    if args.prepare:
        return subprocess.call([sys.executable, str(SCRIPTS_DIR / "kb.py"), "db", "init"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
