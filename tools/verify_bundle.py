#!/usr/bin/env python3
"""Verify all migration manifests, inline files, ZIP objects, and Python syntax.

Verification streams ZIP members without extracting them or creating .pyc files.
No third-party packages are required. Run after all release ZIPs are complete.
"""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys
import tokenize
import zipfile


CHUNK_SIZE = 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


class VerificationError(Exception):
    """A manifest, data integrity, or syntax check failed."""


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise VerificationError("Duplicate JSON key: {!r}".format(key))
        result[key] = value
    return result


def read_json(path):
    with path.open("r", encoding="utf-8-sig") as stream:
        return json.load(stream, object_pairs_hook=unique_keys)


def size(value, description):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise VerificationError("Invalid {}: {!r}".format(description, value))
    return value


def digest(value, description):
    if not isinstance(value, str) or not SHA256.fullmatch(value):
        raise VerificationError("Invalid SHA-256 for {}".format(description))
    return value


def relative_path(value, description):
    if not isinstance(value, str) or not value or "\x00" in value:
        raise VerificationError("Invalid {}: {!r}".format(description, value))
    path = PurePosixPath(value)
    if ("\\" in value or ":" in value or path.is_absolute()
            or PureWindowsPath(value).drive
            or any(part in ("", ".", "..") for part in value.split("/"))):
        raise VerificationError("Unsafe {}: {!r}".format(description, value))
    return path


def rooted(root, value, description):
    path = root.joinpath(*relative_path(value, description).parts)
    try:
        path.resolve().relative_to(root.resolve())
    except (ValueError, RuntimeError) as error:
        raise VerificationError("{} escapes its root: {}".format(description, value)) from error
    return path


def load_manifests(repository):
    file_data = read_json(repository / "manifests" / "files.json")
    archive_data = read_json(repository / "manifests" / "archives.json")
    if not isinstance(file_data, dict) or not isinstance(file_data.get("files"), list):
        raise VerificationError("files.json must contain a files array")
    objects = file_data.get("objects")
    if not isinstance(objects, dict):
        raise VerificationError("files.json must contain an objects mapping")
    if not isinstance(archive_data, dict) or not isinstance(archive_data.get("archives"), list):
        raise VerificationError("archives.json must contain an archives array")
    archives = {}
    archive_names = set()
    for record in archive_data["archives"]:
        if not isinstance(record, dict):
            raise VerificationError("Invalid archive record")
        name = record.get("name")
        if len(relative_path(name, "archive name").parts) != 1 or not name.lower().endswith(".zip"):
            raise VerificationError("Archive must have a plain ZIP filename: {!r}".format(name))
        if name.casefold() in archive_names:
            raise VerificationError("Duplicate archive filename: {}".format(name))
        archive_names.add(name.casefold())
        size(record.get("size"), "archive size")
        digest(record.get("sha256"), name)
        archives[name] = record
    references = {}
    for object_id, record in objects.items():
        digest(object_id, "object ID")
        if not isinstance(record, dict):
            raise VerificationError("Invalid object record: {}".format(object_id))
        expected_size = size(record.get("size"), "object size")
        parts = record.get("parts")
        if not isinstance(parts, list) or not parts:
            raise VerificationError("Object has no parts: {}".format(object_id))
        total = 0
        for part in parts:
            if not isinstance(part, dict):
                raise VerificationError("Invalid object part: {}".format(object_id))
            archive = part.get("archive")
            if not isinstance(archive, str) or archive not in archives:
                raise VerificationError("Unknown archive reference: {!r}".format(archive))
            member = part.get("member")
            relative_path(member, "ZIP member")
            identity = (archive, member)
            if identity in references:
                raise VerificationError("Repeated ZIP member reference: {} / {}".format(archive, member))
            references[identity] = (object_id, size(part.get("size"), "part size"))
            total += part["size"]
        if total != expected_size:
            raise VerificationError("Part sizes do not sum to object size: {}".format(object_id))
    destinations = set()
    used_objects = set()
    for record in file_data["files"]:
        if not isinstance(record, dict):
            raise VerificationError("Invalid file record")
        path = record.get("path")
        relative_path(path, "file path")
        if path.casefold() in destinations:
            raise VerificationError("Duplicate destination path: {}".format(path))
        destinations.add(path.casefold())
        file_size = size(record.get("size"), "file size")
        object_id = digest(record.get("sha256"), path)
        if record.get("storage") == "asset":
            if object_id not in objects or file_size != objects[object_id]["size"]:
                raise VerificationError("Missing or inconsistent object for {}".format(path))
            used_objects.add(object_id)
        elif record.get("storage") != "inline":
            raise VerificationError("Unknown storage for {}".format(path))
    if used_objects != set(objects):
        raise VerificationError("Objects without an asset file mapping: {}".format(len(set(objects) - used_objects)))
    return file_data["files"], objects, archives, references


def verify_file(path, expected_size, expected_hash):
    if not path.is_file() or path.stat().st_size != expected_size:
        raise VerificationError("Missing file or size mismatch: {}".format(path))
    actual_hash = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            actual_hash.update(chunk)
    if actual_hash.hexdigest() != expected_hash:
        raise VerificationError("SHA-256 mismatch: {}".format(path))


def verify_archives(assets, archives, references):
    found = set()
    for index, (name, record) in enumerate(archives.items(), 1):
        path = rooted(assets, name, "archive path")
        verify_file(path, record["size"], record["sha256"])
        with zipfile.ZipFile(path, "r") as archive:
            member_names = set()
            for info in archive.infolist():
                relative_path(info.filename, "ZIP member")
                if info.filename in member_names or info.is_dir():
                    raise VerificationError("Duplicate or directory ZIP entry: {} / {}".format(name, info.filename))
                member_names.add(info.filename)
                identity = (name, info.filename)
                if identity not in references:
                    raise VerificationError("Unreferenced ZIP entry: {} / {}".format(*identity))
                if info.file_size != references[identity][1]:
                    raise VerificationError("ZIP member size mismatch: {} / {}".format(*identity))
                found.add(identity)
        print("Archive {}/{} verified: {}".format(index, len(archives), name), flush=True)
    missing = set(references) - found
    if missing:
        raise VerificationError("Manifest references missing ZIP members: {!r}".format(sorted(missing)[:5]))


def verify_objects(assets, objects):
    total_bytes = 0
    for index, (object_id, record) in enumerate(objects.items(), 1):
        whole_hash = hashlib.sha256()
        whole_size = 0
        for part in record["parts"]:
            path = rooted(assets, part["archive"], "archive path")
            with zipfile.ZipFile(path, "r") as archive:
                info = archive.getinfo(part["member"])
                part_size = 0
                # ZipExtFile checks CRC when read to EOF, in addition to the
                # archive hash, per-part sizes, and whole-object SHA below.
                with archive.open(info, "r") as stream:
                    for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
                        part_size += len(chunk)
                        if part_size > part["size"]:
                            raise VerificationError("ZIP member exceeded declared size: {}".format(part["member"]))
                        whole_hash.update(chunk)
                if part_size != part["size"]:
                    raise VerificationError("Truncated ZIP member: {}".format(part["member"]))
                whole_size += part_size
        if whole_size != record["size"] or whole_hash.hexdigest() != object_id:
            raise VerificationError("Reassembled object size or SHA-256 mismatch: {}".format(object_id))
        total_bytes += whole_size
        if index % 25 == 0 or index == len(objects):
            print("Objects {}/{} verified; {:.2f} GiB streamed.".format(index, len(objects), total_bytes / 1024**3), flush=True)
    return total_bytes


def compile_python(repository):
    count = 0
    for path in sorted(repository.rglob("*.py")):
        rooted(repository, path.relative_to(repository).as_posix(), "Python source")
        with tokenize.open(path) as stream:
            compile(stream.read(), str(path), "exec")
        count += 1
    return count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--assets", type=Path, help="ZIP directory (default: ../release_assets beside repository)")
    args = parser.parse_args(argv)
    repository = Path(__file__).resolve().parents[1]
    assets = args.assets.expanduser().resolve() if args.assets else repository.parent / "release_assets"
    try:
        files, objects, archives, references = load_manifests(repository)
        inline = [record for record in files if record["storage"] == "inline"]
        for record in inline:
            verify_file(rooted(repository, record["path"], "inline path"), record["size"], record["sha256"])
        print("Inline source copies verified: {}".format(len(inline)), flush=True)
        verify_archives(assets, archives, references)
        streamed = verify_objects(assets, objects)
        compiled = compile_python(repository)
        print("Bundle verified: {} mapped files, {} inline files, {} objects, {} ZIPs; {:.2f} GiB streamed; {} Python files compile.".format(
            len(files), len(inline), len(objects), len(archives), streamed / 1024**3, compiled))
        print("No archive contents were extracted and no .pyc files were created.")
        return 0
    except (VerificationError, OSError, ValueError, KeyError, TypeError, RuntimeError,
            SyntaxError, UnicodeError, zipfile.BadZipFile, NotImplementedError) as error:
        print("ERROR: {}: {}".format(type(error).__name__, error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
