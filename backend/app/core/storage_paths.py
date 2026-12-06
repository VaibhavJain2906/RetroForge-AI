from pathlib import Path, PurePosixPath
from app.config import settings


class StoragePathError(ValueError):
    """Raised when a storage path is invalid, uses traversal, or escapes STORAGE_DIR."""
    pass


def to_storage_relative(path: Path | str) -> str:
    """
    Converts a path inside settings.STORAGE_DIR into a portable POSIX relative path.
    If the path is outside STORAGE_DIR, raises StoragePathError.
    """
    root = settings.STORAGE_DIR.resolve()
    p = Path(path)
    if not p.is_absolute():
        candidate = (root / p).resolve()
    else:
        candidate = p.resolve()

    if not candidate.is_relative_to(root):
        raise StoragePathError(f"Path '{path}' is outside storage root '{root}'.")
    return candidate.relative_to(root).as_posix()


def resolve_storage_path(stored_path: str) -> Path:
    """
    Safely resolves a stored database path (relative, legacy Windows, or legacy macOS)
    against the active settings.STORAGE_DIR. Rejects traversal and symlinks escaping root.
    """
    if not stored_path or "\x00" in stored_path:
        raise StoragePathError("Empty or null-byte storage path.")

    normalized = stored_path.replace("\\", "/")
    if ".." in PurePosixPath(normalized).parts:
        raise StoragePathError(f"Path traversal prohibited in storage path: {stored_path}")

    root = settings.STORAGE_DIR.resolve()

    # 1. Relative path
    if not (normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":")):
        candidate = (root / normalized).resolve()
        if not candidate.is_relative_to(root):
            raise StoragePathError(f"Resolved path escapes storage root: {stored_path}")
        return candidate

    # 2. Absolute path currently inside active STORAGE_DIR
    abs_p = Path(normalized)
    try:
        resolved_abs = abs_p.resolve()
        if resolved_abs.is_relative_to(root):
            return resolved_abs
    except Exception:
        pass

    # 3. Relocated legacy absolute path containing 'storage/' segment
    lower = normalized.lower()
    marker = "/storage/"
    idx = lower.rfind(marker)
    if idx != -1:
        rel_part = normalized[idx + len(marker):].lstrip("/")
        if ".." in PurePosixPath(rel_part).parts:
            raise StoragePathError(f"Path traversal in relocated suffix: {stored_path}")
        candidate = (root / rel_part).resolve()
        if not candidate.is_relative_to(root):
            raise StoragePathError(f"Relocated path escapes storage root: {stored_path}")
        return candidate

    raise StoragePathError(f"Absolute path outside storage root cannot be resolved: {stored_path}")
