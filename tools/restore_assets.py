#!/usr/bin/env python3
"""Restore and verify migration assets using only the Python standard library.

Examples (run from any working directory)::

    python tools/restore_assets.py --list
    python tools/restore_assets.py --assets ../release_assets
    python tools/restore_assets.py --all
    python tools/restore_assets.py --groups core,ablation --verify

The manifests are resolved relative to this script, never to the shell directory.
ZIP files contain content-addressed object pieces; no ZIP member is extracted to
an arbitrary filesystem path. Existing different files are never overwritten.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import sys
import tempfile
import zipfile


CHUNK_SIZE = 1024 * 1024
SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")


class RestoreError(Exception):
    """A recoverable input, integrity, or filesystem error."""


def safe_relative(value, description):
    if not isinstance(value, str) or not value or "\x00" in value:
        raise RestoreError("Invalid {}: {!r}".format(description, value))
    # Reject alternate separators as well as Windows drive/UNC paths, even when
    # running on Linux. Colons also disallow Windows alternate data streams.
    path = PurePosixPath(value)
    if (
        "\\" in value
        or ":" in value
        or path.is_absolute()
        or PureWindowsPath(value).drive
        or any(part in ("", ".", "..") for part in value.split("/"))
    ):
        raise RestoreError("Unsafe {}: {!r}".format(description, value))
    return path


def size_value(value, description):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise RestoreError("Invalid {}: {!r}".format(description, value))
    return value


def digest_value(value, description):
    if not isinstance(value, str) or not SHA256_RE.fullmatch(value):
        raise RestoreError("Invalid SHA-256 for {}".format(description))
    return value


def rooted_path(root, relative, description):
    relative = safe_relative(relative, description)
    target = root.joinpath(*relative.parts)
    # resolve() follows symlinks and Windows junctions, including existing
    # ancestors of not-yet-created targets.
    try:
        target.resolve().relative_to(root.resolve())
    except (ValueError, RuntimeError) as exc:
        raise RestoreError("{} escapes its allowed directory: {}".format(description, relative)) from exc
    return target


def read_json(path):
    try:
        with path.open("r", encoding="utf-8-sig") as stream:
            return json.load(stream)
    except (OSError, ValueError) as exc:
        raise RestoreError("Cannot read manifest {}: {}".format(path, exc)) from exc


def load_manifests(repository):
    files_data = read_json(repository / "manifests" / "files.json")
    archives_data = read_json(repository / "manifests" / "archives.json")
    if not isinstance(files_data, dict) or not isinstance(files_data.get("files"), list):
        raise RestoreError("files.json must contain a files list")
    objects = files_data.get("objects")
    if not isinstance(objects, dict):
        raise RestoreError("files.json must contain an objects mapping")
    if not isinstance(archives_data, dict) or not isinstance(archives_data.get("archives"), list):
        raise RestoreError("archives.json must contain an archives list")

    archives = {}
    for record in archives_data["archives"]:
        if not isinstance(record, dict):
            raise RestoreError("Invalid archive record")
        name = record.get("name")
        relative = safe_relative(name, "archive name")
        if len(relative.parts) != 1 or not name.lower().endswith(".zip"):
            raise RestoreError("Archive name must be a plain ZIP filename: {!r}".format(name))
        if name in archives:
            raise RestoreError("Duplicate archive name: {}".format(name))
        size_value(record.get("size"), "archive size")
        digest_value(record.get("sha256"), name)
        archives[name] = record

    for digest, record in objects.items():
        digest_value(digest, "object identifier")
        if not isinstance(record, dict):
            raise RestoreError("Invalid object record: {}".format(digest))
        object_size = size_value(record.get("size"), "object size")
        parts = record.get("parts")
        if not isinstance(parts, list) or not parts:
            raise RestoreError("Object has no parts: {}".format(digest))
        total = 0
        for part in parts:
            if not isinstance(part, dict):
                raise RestoreError("Invalid object part: {}".format(digest))
            name = part.get("archive")
            if not isinstance(name, str) or name not in archives:
                raise RestoreError("Object references an unknown archive: {!r}".format(name))
            safe_relative(part.get("member"), "ZIP member")
            total += size_value(part.get("size"), "part size")
        if total != object_size:
            raise RestoreError("Part sizes do not match object size: {}".format(digest))

    destinations = set()
    for record in files_data["files"]:
        if not isinstance(record, dict):
            raise RestoreError("Invalid file record")
        path = record.get("path")
        safe_relative(path, "destination path")
        # Windows filenames are case-insensitive on the original target host.
        identity = path.casefold() if os.name == "nt" else path
        if identity in destinations:
            raise RestoreError("Duplicate destination path: {}".format(path))
        destinations.add(identity)
        size_value(record.get("size"), "file size")
        digest = digest_value(record.get("sha256"), path)
        if not isinstance(record.get("group"), str) or not record["group"]:
            raise RestoreError("File has no group: {}".format(path))
        if record.get("storage") not in ("inline", "asset"):
            raise RestoreError("Unknown storage for {}".format(path))
        if record["storage"] == "asset":
            if digest not in objects or record["size"] != objects[digest]["size"]:
                raise RestoreError("Missing or inconsistent object for {}".format(path))
    return files_data["files"], objects, archives


def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            chunk = stream.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def matches_file(path, record):
    return (
        path.is_file()
        and path.stat().st_size == record["size"]
        and hash_file(path) == record["sha256"]
    )


def selected_archives(files, objects):
    # Select by file membership: deduplicated objects can serve several groups.
    digests = {record["sha256"] for record in files if record["storage"] == "asset"}
    return sorted({part["archive"] for digest in digests for part in objects[digest]["parts"]})


def show_groups(files, objects, selected_groups, assets):
    for group in sorted({record["group"] for record in files}):
        records = [record for record in files if record["group"] == group]
        marker = "selected" if group in selected_groups else "optional"
        print("{} [{}]: {} files, {:.2f} MiB".format(
            group, marker, len(records), sum(record["size"] for record in records) / (1024 * 1024)))
        names = selected_archives(records, objects)
        if not names:
            print("  ZIPs: none (inline files only)")
        for name in names:
            archive_path = rooted_path(assets, name, "archive path")
            print("  {} [{}]".format(name, "present" if archive_path.is_file() else "missing"))
    print("Asset directory: {}".format(assets))


def verify_files(repository, files):
    errors = []
    for record in files:
        path = rooted_path(repository, record["path"], "destination")
        if not matches_file(path, record):
            errors.append("Missing or different: {}".format(record["path"]))
    if errors:
        raise RestoreError("Verification failed:\n  " + "\n  ".join(errors))
    print("Verified {} files (size and SHA-256).".format(len(files)))


def verify_archives(assets, names, archives):
    missing = []
    for name in names:
        path = rooted_path(assets, name, "archive path")
        if not path.is_file():
            missing.append(name)
    if missing:
        raise RestoreError("Missing ZIP archives in {}:\n  {}\nDownload these files, then rerun with --assets PATH.".format(
            assets, "\n  ".join(missing)))
    for index, name in enumerate(names, 1):
        path = rooted_path(assets, name, "archive path")
        if not matches_file(path, archives[name]):
            raise RestoreError("ZIP size or SHA-256 mismatch: {}".format(name))
        if not zipfile.is_zipfile(path):
            raise RestoreError("Not a valid ZIP archive: {}".format(name))
        print("Archive verified {}/{}: {}".format(index, len(names), name), flush=True)


def new_temporary(target):
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".restore-", suffix=".tmp", dir=str(target.parent))
    return descriptor, Path(name)


def install_new(temp_path, target):
    # Exclusive destination creation also protects against a destination that
    # appeared after the preflight. Never use os.replace(), which overwrites.
    created = False
    try:
        with target.open("xb") as destination:
            created = True
            with temp_path.open("rb") as source:
                shutil.copyfileobj(source, destination, CHUNK_SIZE)
    except BaseException:
        if created:
            target.unlink(missing_ok=True)
        raise


def restore_files(repository, assets, files, objects, archives):
    pending = {}
    inline_errors = []
    conflicts = []
    skipped = 0
    for record in files:
        target = rooted_path(repository, record["path"], "destination")
        if target.exists() or target.is_symlink():
            if matches_file(target, record):
                skipped += 1
                continue
            conflicts.append(record["path"])
        elif record["storage"] == "inline":
            inline_errors.append(record["path"])
        else:
            pending.setdefault(record["sha256"], []).append(record)
    if conflicts:
        raise RestoreError("Existing different files will not be overwritten:\n  " + "\n  ".join(conflicts))
    if inline_errors:
        raise RestoreError("Missing inline files; restore these from the Git repository:\n  " + "\n  ".join(inline_errors))

    required_bytes = sum(record["size"] for records in pending.values() for record in records)
    # Reassembly keeps one temporary complete object while installing its copies.
    required_bytes += max((objects[key]["size"] for key in pending), default=0)
    available_bytes = shutil.disk_usage(repository).free
    if available_bytes < required_bytes:
        raise RestoreError("Insufficient free disk space: approximately {:.2f} GiB required, {:.2f} GiB available. Select fewer --groups or restore on a larger disk.".format(
            required_bytes / 1024**3, available_bytes / 1024**3))

    # Verify every required selected archive before creating output files. This
    # intentionally checks the full selected set, including already restored
    # objects; --verify is available when the ZIPs are no longer needed.
    names = selected_archives(files, objects)
    verify_archives(assets, names, archives)
    restored = 0
    for digest, records in pending.items():
        first = rooted_path(repository, records[0]["path"], "destination")
        descriptor, temporary = new_temporary(first)
        try:
            whole_hash = hashlib.sha256()
            whole_size = 0
            with os.fdopen(descriptor, "wb") as destination:
                for part in objects[digest]["parts"]:
                    archive_path = rooted_path(assets, part["archive"], "archive path")
                    with zipfile.ZipFile(archive_path, "r") as archive:
                        matches = [item for item in archive.infolist() if item.filename == part["member"]]
                        if len(matches) != 1 or matches[0].is_dir():
                            raise RestoreError("Missing, duplicated, or invalid ZIP member: {} / {}".format(
                                part["archive"], part["member"]))
                        info = matches[0]
                        if info.file_size != part["size"]:
                            raise RestoreError("ZIP member size mismatch: {}".format(part["member"]))
                        part_size = 0
                        with archive.open(info, "r") as source:
                            while True:
                                chunk = source.read(CHUNK_SIZE)
                                if not chunk:
                                    break
                                part_size += len(chunk)
                                if part_size > part["size"]:
                                    raise RestoreError("ZIP member exceeds expected size: {}".format(part["member"]))
                                whole_hash.update(chunk)
                                destination.write(chunk)
                        if part_size != part["size"]:
                            raise RestoreError("Truncated ZIP member: {}".format(part["member"]))
                        whole_size += part_size
            if whole_size != objects[digest]["size"] or whole_hash.hexdigest() != digest:
                raise RestoreError("Reassembled object size or SHA-256 mismatch: {}".format(digest))
            for record in records:
                target = rooted_path(repository, record["path"], "destination")
                target.parent.mkdir(parents=True, exist_ok=True)
                # Check again after directory creation (symlinks/junctions).
                rooted_path(repository, record["path"], "destination")
                install_new(temporary, target)
                restored += 1
                print("Restored: {}".format(record["path"]), flush=True)
        finally:
            temporary.unlink(missing_ok=True)
    print("Restore complete: {} restored, {} already matching.".format(restored, skipped))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--assets", type=Path, help="ZIP directory (default: ../release_assets beside repository)")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--groups", help="Comma-separated groups (default: core)")
    selection.add_argument("--all", action="store_true", help="Select every group")
    parser.add_argument("--list", action="store_true", help="List all groups and their required ZIPs without restoring")
    parser.add_argument("--verify", action="store_true", help="Check selected restored and inline files; ZIPs are not required")
    args = parser.parse_args(argv)
    repository = Path(__file__).resolve().parent.parent
    assets = args.assets.expanduser().resolve() if args.assets else repository.parent / "release_assets"
    try:
        files, objects, archives = load_manifests(repository)
        known_groups = {record["group"] for record in files}
        selected_groups = known_groups if args.all else {part.strip() for part in (args.groups or "core").split(",")}
        if not selected_groups or "" in selected_groups:
            raise RestoreError("--groups requires one or more nonempty group names")
        unknown = selected_groups - known_groups
        if unknown:
            raise RestoreError("Unknown groups: {}. Available: {}".format(
                ", ".join(sorted(unknown)), ", ".join(sorted(known_groups))))
        selected_files = [record for record in files if record["group"] in selected_groups]
        if args.list:
            show_groups(files, objects, selected_groups, assets)
        elif args.verify:
            verify_files(repository, selected_files)
        else:
            restore_files(repository, assets, selected_files, objects, archives)
        return 0
    except (RestoreError, OSError, ValueError, KeyError, zipfile.BadZipFile, RuntimeError) as exc:
        print("ERROR: {}".format(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
