from __future__ import annotations

import os
import stat
import unittest
from unittest.mock import patch

from helpers import TempDir

from graph_ids import IdMap


class IdMapTest(unittest.TestCase):
    def setUp(self):
        self._temp = TempDir()
        self.temp = self._temp.__enter__()
        self.path = self.temp / "state" / "graph-ids.sqlite3"

    def tearDown(self):
        self._temp.__exit__(None, None, None)

    def test_uid_is_stable_across_reopen(self):
        first = IdMap(self.path)
        uid = first.uid("AAA=")
        self.assertEqual(uid, 1)
        self.assertEqual(first.uid("AAA="), uid)
        first.close()
        second = IdMap(self.path)
        self.assertEqual(second.uid("AAA="), uid)
        self.assertEqual(second.immutable_id(uid), "AAA=")
        self.assertIsNone(second.immutable_id(99))
        second.close()

    def test_two_ids_get_distinct_uids(self):
        ids = IdMap(self.path)
        self.assertNotEqual(ids.uid("AAA="), ids.uid("BBB="))
        ids.close()

    def test_uidvalidity_per_folder_stable(self):
        ids = IdMap(self.path)
        inbox = ids.uidvalidity("folder-inbox")
        junk = ids.uidvalidity("folder-junk")
        self.assertNotEqual(inbox, junk)
        self.assertTrue(0 < inbox < 2 ** 31 and 0 < junk < 2 ** 31)
        ids.close()
        again = IdMap(self.path)
        self.assertEqual(again.uidvalidity("folder-inbox"), inbox)
        again.close()

    def test_recreated_map_changes_uidvalidity(self):
        seen = set()
        for _ in range(5):
            ids = IdMap(self.path)
            seen.add(ids.uidvalidity("folder-inbox"))
            ids.close()
            self.path.unlink()
        self.assertEqual(len(seen), 5)

    def test_uidvalidity_includes_file_epoch(self):
        with patch("graph_ids.secrets.randbelow", return_value=41):
            ids = IdMap(self.path)
        self.assertEqual(ids.uidvalidity("folder-inbox"), 42 * 1000 + 1)
        self.assertEqual(ids.uidvalidity("folder-junk"), 42 * 1000 + 2)
        ids.close()
        with patch("graph_ids.secrets.randbelow", return_value=7):
            again = IdMap(self.path)  # the epoch is read from the file, not drawn again
        self.assertEqual(again.uidvalidity("folder-inbox"), 42 * 1000 + 1)
        again.close()

    def _interleave(self, first, second, marker):
        """Run `second`'s call right after `first` first reads the table named by `marker`."""
        real = first.connection

        class Proxy:
            fired = False

            def execute(self, sql, *args):
                result = real.execute(sql, *args)
                if not Proxy.fired and sql.lstrip().upper().startswith("SELECT") and marker in sql:
                    Proxy.fired = True
                    second()
                return result

            def commit(self):
                return real.commit()

            def close(self):
                return real.close()

        first.connection = Proxy()

    def test_uid_survives_a_second_map_inserting_in_between(self):
        first = IdMap(self.path)
        second = IdMap(self.path)
        self._interleave(first, lambda: second.uid("AAA="), "FROM ids")
        try:
            uid = first.uid("AAA=")
            self.assertEqual(uid, second.uid("AAA="))
        finally:
            first.close()
            second.close()

    def test_uidvalidity_survives_a_second_map_inserting_in_between(self):
        first = IdMap(self.path)
        second = IdMap(self.path)
        self._interleave(first, lambda: second.uidvalidity("folder-inbox"), "FROM folders")
        try:
            value = first.uidvalidity("folder-inbox")
            self.assertEqual(value, second.uidvalidity("folder-inbox"))
        finally:
            first.close()
            second.close()

    def test_adopt_conflict_raises(self):
        ids = IdMap(self.path)
        ids.adopt(5, "AAA=")
        with self.assertRaises(ValueError):
            ids.adopt(5, "BBB=")
        with self.assertRaises(ValueError):
            ids.adopt(6, "AAA=")
        ids.close()

    def test_adopt_then_lookup(self):
        ids = IdMap(self.path)
        ids.adopt(41, "AAA=")
        ids.adopt(41, "AAA=")
        self.assertEqual(ids.uid("AAA="), 41)
        self.assertEqual(ids.immutable_id(41), "AAA=")
        self.assertEqual(ids.uid("BBB="), 42)
        ids.close()

    def test_uses_wal_and_normal_sync(self):
        ids = IdMap(self.path)
        try:
            mode = ids.connection.execute("PRAGMA journal_mode").fetchone()[0]
            sync = ids.connection.execute("PRAGMA synchronous").fetchone()[0]
        finally:
            ids.close()
        self.assertEqual(mode.lower(), "wal")
        self.assertEqual(sync, 1)  # NORMAL

    @unittest.skipIf(os.name == "nt", "POSIX permissions only")
    def test_side_files_are_private_on_posix(self):
        ids = IdMap(self.path)
        try:
            ids.uid("AAA=")
            for suffix in ("-wal", "-shm"):
                side = self.path.with_name(self.path.name + suffix)
                if side.exists():
                    self.assertEqual(stat.S_IMODE(side.stat().st_mode), 0o600)
        finally:
            ids.close()

    @unittest.skipIf(os.name == "nt", "POSIX permissions only")
    def test_file_is_private_on_posix(self):
        IdMap(self.path).close()
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
