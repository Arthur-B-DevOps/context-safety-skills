import importlib.util
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/recover-memory-history/scripts/recover.py"
spec = importlib.util.spec_from_file_location("recover", SCRIPT)
recover = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recover)


def row(mid="fruit", day=2, summary="pear", topic="context-orchard"):
    return dict(id=mid, topic=topic, created_at="2020-01-01T00:00:00Z",
                updated_at=f"2020-01-{day:02d}T00:00:00Z", summary=summary)


def write(path, *items):
    path.write_text("".join(json.dumps(x) + "\n" for x in items), encoding="utf-8")
    return path


class History(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.base = Path(work.name).resolve()
        self.out = self.base / "history"
        self.out.mkdir()
        self.old = write(self.base / "old.jsonl", row())
        self.current = write(self.base / "latest.jsonl", row(day=6, summary="apple"))
        self.args = SimpleNamespace(current=self.current, snapshot=[self.old],
                                    topic="context-orchard", out=self.out, apply=None)

    def run_plan(self):
        return recover.run(self.args)

    def apply(self):
        self.args.apply = None
        self.args.apply = self.run_plan()["plan"]
        return self.run_plan()

    def test_preview_apply_and_repeat(self):
        source = self.current.read_bytes()
        preview = self.run_plan()
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertNotIn("pear", json.dumps(preview))
        self.assertEqual(self.apply()["created"], 1)
        note, = self.out.iterdir()
        before = note.stat().st_mtime_ns
        self.assertIn("pear", note.read_text())
        self.assertEqual(self.apply()["new"], 0)
        self.assertEqual(note.stat().st_mtime_ns, before)
        self.assertEqual(self.current.read_bytes(), source)

    def test_earlier_observation_does_not_rename_content(self):
        self.apply()
        self.args.snapshot.append(write(self.base / "other.jsonl", row(day=1)))
        self.assertEqual(self.apply()["existing"], 1)
        self.assertEqual(len(list(self.out.iterdir())), 1)

    def test_conflict_holds_entire_id_and_isolates_topics(self):
        write(self.current, row(day=6, summary="apple"), row("x", topic="other"), row("ok",4,"lime"))
        write(self.old, row(), row("x", topic="other"), row("ok",2,"lemon"), row("missing"))
        self.args.snapshot.append(write(self.base / "another.jsonl", row(summary="plum")))
        stats = self.apply()
        self.assertEqual((stats["conflicts"],stats["missing_current"],stats["created"]), (1,1,1))
        note, = self.out.iterdir()
        self.assertIn("lemon", note.read_text())

    def test_changed_topic_birth_and_future(self):
        for conflicting in (row(topic="other"),dict(row(),created_at="2019-02-01T00:00:00Z"),
                            row(day=7),row(day=6)):
            write(self.old, conflicting)
            self.assertEqual(self.apply()["conflicts"], 1)
            self.assertFalse(list(self.out.iterdir()))

    def test_no_history_and_duplicate_ids(self):
        write(self.old, row(summary="apple"))
        self.assertEqual(self.run_plan()["no_prior_text"], 1)
        write(self.old,row(),row())
        with self.assertRaises(recover.Halt):
            self.run_plan()

    def test_changed_plan_and_manual_edit(self):
        self.args.apply = self.run_plan()["plan"]
        write(self.old, row(summary="plum"))
        with self.assertRaises(recover.Halt):
            self.run_plan()
        self.apply()
        note, = self.out.iterdir()
        note.write_text("manual")
        with self.assertRaises(recover.Halt):
            self.apply()
        self.assertEqual(note.read_text(), "manual")

    def test_source_changes_while_reading(self):
        load = recover.load

        def concurrent(path):
            result = load(path)
            if path == self.old:
                write(self.old, row(summary="a different value"))
            return result

        with patch.object(recover, "load", concurrent), self.assertRaises(recover.Halt):
            self.run_plan()
        self.assertFalse(list(self.out.iterdir()))

    def test_invalid_timestamp_and_duplicate_key(self):
        write(self.old,dict(row(),updated_at="2020-01-01"))
        with self.assertRaises(recover.Halt):
            self.apply()
        self.old.write_text('{"id":"fruit","id":"seed"}\n')
        with self.assertRaises(recover.Halt):
            self.apply()

    def test_offline_sqlite(self):
        database = self.base / "snapshot.sqlite"
        con = sqlite3.connect(database)
        con.execute("CREATE TABLE memories(id,topic,created_at,updated_at,summary)")
        con.execute("INSERT INTO memories VALUES(?,?,?,?,?)", tuple(row().values()))
        con.commit()
        con.close()
        before = database.read_bytes()
        self.args.snapshot = [database]
        self.assertEqual(self.apply()["created"], 1)
        self.assertEqual(before,database.read_bytes())
        Path(str(database)+"-wal").touch()
        with self.assertRaises(recover.Halt):
            self.apply()

    def test_link_and_concurrent_writer(self):
        alias = self.base / "alias.jsonl"
        alias.symlink_to(self.old)
        self.args.snapshot = [alias]
        with self.assertRaises(recover.Halt):
            self.apply()
        existing = self.out / "new.md"
        existing.write_bytes(b"winner")
        with self.assertRaises(recover.Halt):
            recover.publish(self.out, existing.name, b"loser")
        self.assertEqual(existing.read_bytes(), b"winner")


if __name__ == "__main__":
    unittest.main()
