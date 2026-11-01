"""Manifestos atômicos, identificação de insumos e exclusão mútua."""

import hashlib
import json
import os
import platform
import subprocess
from contextlib import contextmanager
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path


def now():
    return datetime.now(UTC).isoformat()


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def read_json(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def inventory(paths):
    return {
        str(Path(path).resolve()): {"sha256": file_hash(path), "bytes": Path(path).stat().st_size}
        for path in paths
    }


def verify_inventory(records):
    for name, record in records.items():
        path = Path(name)
        if not path.is_file() or file_hash(path) != record["sha256"]:
            raise ValueError(f"Integridade divergente ou arquivo ausente: {path}")


def environment():
    versions = {"python": platform.python_version()}
    for package in (
        "floresta-plantada-maranhao",
        "numpy",
        "rasterio",
        "pyproj",
        "geopandas",
        "geedim",
    ):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = None
    root = Path(__file__).resolve().parents[2]
    try:
        commit = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True
        ).strip()
        dirty = bool(
            subprocess.check_output(
                ["git", "-C", str(root), "status", "--porcelain"], text=True
            ).strip()
        )
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = None, None
    # O hash dos fontes distingue implementações ainda sem commit.
    source_files = sorted(Path(__file__).parent.glob("*.py"))
    return {
        "versions": versions,
        "git_commit": commit,
        "git_dirty": dirty,
        "source_hash": identity({p.name: file_hash(p) for p in source_files}),
    }


@contextmanager
def exclusive_lock(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ".lock"
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise ValueError(
            f"Execução já bloqueada: {path}. Confira o processo antes de remover."
        ) from error
    try:
        with os.fdopen(descriptor, "w") as stream:
            stream.write(f"pid={os.getpid()} started={now()}\n")
        yield
    finally:
        path.unlink(missing_ok=True)
