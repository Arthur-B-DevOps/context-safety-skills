"""Compare local, trusted snapshots and add separate history notes. Python 3.10+."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
import tempfile

FIELDS = ("id", "topic", "created_at", "updated_at", "summary")


class Halt(Exception):
    pass


def digest(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()


def timestamp(text):
    when = dt.datetime.fromisoformat(text.removesuffix("Z") + ("+00:00" if text.endswith("Z") else ""))
    if when.tzinfo is None:
        raise Halt("Timezone missing")
    return when.astimezone(dt.timezone.utc).isoformat(timespec="microseconds")


def unique(items):
    data = {}
    for key, value in items:
        if key in data:
            raise Halt("Duplicate JSON key")
        data[key] = value
    return data


def metadata(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or path.resolve() != path:
        raise Halt("Use regular files without symlinks")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def records(path):
    if path.suffix.lower() == ".jsonl":
        with path.open(encoding="utf-8-sig") as stream:
            for line in stream:
                yield json.loads(line, object_pairs_hook=unique)
        return
    if any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-journal", "-shm")):
        raise Halt("Use a self-contained offline SQLite backup")
    # immutable prevents SQLite from creating lock or journal sidecars.
    con = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        con.execute("PRAGMA trusted_schema=OFF")
        con.execute("PRAGMA query_only=ON")
        if con.execute("SELECT type FROM sqlite_master WHERE name='memories'").fetchone() != ("table",):
            raise Halt("Expected the memories table")
        for row in con.execute("SELECT id,topic,created_at,updated_at,summary FROM memories"):
            yield dict(zip(FIELDS, row))
    finally:
        con.close()


def load(path):
    rows = {}
    for raw in records(path):
        if not isinstance(raw, dict) or any(
            not isinstance(raw.get(k), str) or not raw[k].strip() or "\x00" in raw[k] for k in FIELDS
        ):
            raise Halt("Missing or invalid field")
        mid, topic, created, updated, body = (raw[k] for k in FIELDS)
        if mid in rows:
            raise Halt("Duplicate ID within a snapshot")
        created, updated = timestamp(created), timestamp(updated)
        if updated < created:
            raise Halt("Update precedes creation")
        rows[mid] = (topic, created, updated, body)
    if not rows:
        raise Halt("Empty snapshot")
    return rows


def note(mid, row):
    topic, created, _, body = row
    identity = digest(canonical([topic, mid, created]))
    # Identity and text define a version. Extra observations cannot rename it.
    name = "history-" + digest(canonical([identity, body])) + ".md"
    payload = json.dumps(dict(id=mid, topic=topic, created_at=created, summary=body), ensure_ascii=False)
    # An indented JSON literal preserves the exact string, including line endings.
    data = "# Recovered memory\n\nHistorical value. Current record unchanged.\n\n    " + payload + "\n"
    return name, data.encode()


def plan(inputs, topic):
    current, *snapshots = inputs
    candidates = {mid for group in inputs for mid, row in group.items() if row[0] == topic}
    totals = dict(ids=len(candidates), conflicts=0, missing_current=0, no_prior_text=0, with_history=0)
    notes = {}
    for mid in sorted(candidates):
        if mid not in current:
            totals["missing_current"] += 1
            continue
        now = current[mid]
        seen = {now[2]: now[3]}
        versions = set()
        for group in snapshots:
            if mid not in group:
                continue
            then = group[mid]
            _, created, updated, text = then
            if (then[:2] != now[:2] or updated > now[2] or
                    seen.setdefault(updated, text) != text):
                totals["conflicts"] += 1
                break
            if updated < now[2] and text != now[3]:
                versions.add(then)
        else:
            totals["with_history" if versions else "no_prior_text"] += 1
            distinct = {}
            for row in sorted(versions):
                distinct.setdefault(row[3], row)
            for row in distinct.values():
                name, data = note(mid, row)
                if name in notes and notes[name] != data:
                    raise Halt("Version collision")
                notes[name] = data
    return totals, notes


def present(path, data):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if (not stat.S_ISREG(info.st_mode) or info.st_size != len(data)
            or path.read_bytes() != data):
        raise Halt("Output conflict. Existing files were preserved")
    return True


def publish(folder, name, data):
    # Atomic no-replace link. A concurrent writer can only win, never be overwritten.
    path = folder / name
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        scratch = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.link(scratch, path)
        except FileExistsError:
            if not present(path, data):
                raise Halt("Output changed during export")
            return False
        finally:
            scratch.unlink()
    return True


def run(args):
    files = [p.absolute() for p in [args.current, *args.snapshot]]
    folder = args.out.absolute()
    if folder.resolve() != folder or not folder.is_dir():
        raise Halt("Choose an existing output directory without symlinks")
    if not args.topic.strip():
        raise Halt("Choose one topic")
    before = [metadata(p) for p in files]
    if len({m[:2] for m in before}) != len(before):
        raise Halt("Supply distinct inputs")
    inputs = [load(path) for path in files]
    counts, notes = plan(inputs, args.topic)
    hashes = {name: digest(data) for name, data in notes.items()}
    token = digest(canonical([str(folder), args.topic, [str(p) for p in files],
                              [digest(canonical(g)) for g in inputs], hashes]))
    if args.apply is not None and args.apply != token:
        raise Halt("Plan changed. Preview again")
    new = {n: data for n, data in notes.items() if not present(folder / n, data)}
    if before != [metadata(p) for p in files]:
        raise Halt("Input changed during read. Retry with stable snapshots")
    counts.update(plan=token, versions=len(notes), existing=len(notes)-len(new), new=len(new), created=0)
    if args.apply is not None:
        for name, data in new.items():
            counts["created"] += int(publish(folder, name, data))
        if not all(present(folder / n, data) for n, data in notes.items()):
            raise Halt("Readback incomplete. Preview again")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", required=True, type=Path)
    parser.add_argument("--snapshot", action="append", required=True, type=Path)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--apply", metavar="PREVIEW_DIGEST")
    try:
        print(json.dumps(run(parser.parse_args()), sort_keys=True))
    except Halt as error:
        print(str(error), file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error, ValueError, OverflowError, RecursionError, RuntimeError):
        print("Could not validate local input or output. Check format and permissions.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
