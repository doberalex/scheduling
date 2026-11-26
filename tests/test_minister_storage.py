import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.services import settings_store


class AsyncContext:
    def __init__(self, value):
        self.value = value

    async def __aenter__(self):
        return self.value

    async def __aexit__(self, *args):
        return False


class FakeCursor:
    def __init__(self, adjacent_count=0):
        self.adjacent_count = adjacent_count
        self.queries = []

    async def execute(self, query, params=()):
        self.queries.append((query, params))

    async def fetchone(self):
        query = self.queries[-1][0]
        if "SELECT slot_type FROM schedule_slots" in query:
            return ("sun",)
        if "ABS(s.slot_no" in query:
            return (self.adjacent_count,)
        raise AssertionError(query)

    async def fetchall(self):
        query = self.queries[-1][0]
        if "sp.is_minister_assignment=1" in query:
            return [("Алексей Б.",)]
        if "SELECT name FROM schedule_participants" in query:
            return [("Алексей Б.",), ("Махмуд Х.",)]
        if "sp.is_scheduled=0" in query:
            return []
        raise AssertionError(query)


class MinisterStorageTests(unittest.IsolatedAsyncioTestCase):
    async def run_replacement(self, adjacent_count):
        cursor = FakeCursor(adjacent_count)
        conn = SimpleNamespace(
            cursor=lambda: AsyncContext(cursor),
            begin=AsyncMock(), commit=AsyncMock(), rollback=AsyncMock(),
        )
        pool = SimpleNamespace(acquire=lambda: AsyncContext(conn))
        with patch.object(settings_store, "init_db", new_callable=AsyncMock), patch.object(
            settings_store, "connect_db", new_callable=AsyncMock, return_value=pool
        ), patch.object(
            settings_store, "_schedule_id", new_callable=AsyncMock, return_value=1
        ), patch.object(
            settings_store, "_slot_id", new_callable=AsyncMock, return_value=2
        ), patch.object(
            settings_store, "_participant_id", new_callable=AsyncMock, return_value=3
        ), patch.object(settings_store, "_log_attendance_event", new_callable=AsyncMock):
            ok = await settings_store.replace_slot_participants(
                2026, 11, 2, ["Андрей К."], minister_name="Махмуд Х."
            )
        return ok, conn, cursor

    async def test_replacing_minister_commits_both_lists(self):
        ok, conn, cursor = await self.run_replacement(0)
        self.assertTrue(ok)
        conn.commit.assert_awaited_once()
        self.assertTrue(any("DELETE FROM schedule_slot_participants WHERE slot_id=%s AND is_minister_assignment=1" in query for query, _ in cursor.queries))
        self.assertTrue(any("is_minister_assignment, attendance_status" in query for query, _ in cursor.queries))

    async def test_adjacent_appointment_rejects_before_writing(self):
        ok, conn, cursor = await self.run_replacement(1)
        self.assertFalse(ok)
        conn.begin.assert_not_awaited()
        self.assertFalse(any("DELETE FROM schedule_slot_participants" in query for query, _ in cursor.queries))


if __name__ == "__main__":
    unittest.main()
