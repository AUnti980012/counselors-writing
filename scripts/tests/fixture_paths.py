"""测试材料在源码中按实体分目录，在上传包中用前缀区分同名文件。"""
from core.paths import TESTS_DIR, FLAT


def fixture(entity, name):
    if FLAT:
        return TESTS_DIR / f"fixture-{entity}-{name}"
    return TESTS_DIR / "fixtures" / entity / name


def invalid_files(entity):
    target = fixture(entity, "invalid-*.json")
    return sorted(target.parent.glob(target.name))
