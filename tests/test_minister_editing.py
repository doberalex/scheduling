import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app import handlers


class MinisterEditingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.user_id = 62602216
        self.message = SimpleNamespace(
            from_user=SimpleNamespace(id=self.user_id),
            answer=AsyncMock(),
        )
        self.settings = {
            "people": ["Алексей Б.", "Андрей К.", "Махмуд Х."],
            "ministers": ["Алексей Б.", "Махмуд Х."],
        }
        self.saved = {
            "slots": [
                {
                    "slot_no": 1,
                    "slot_type": "fri",
                    "participants": [],
                },
                {
                    "slot_no": 2,
                    "slot_type": "sun",
                    "participants": [
                        {"name": "Алексей Б.", "is_minister_assignment": True},
                    ],
                },
            ],
        }

    def tearDown(self):
        handlers.pending_actions.pop(self.user_id, None)

    async def test_ministers_are_offered_for_friday_and_sunday_edits(self):
        with patch.object(handlers, "get_saved_schedule", new_callable=AsyncMock, return_value=self.saved), patch.object(
            handlers, "load_settings", new_callable=AsyncMock, return_value=self.settings
        ):
            for slot_no in (1, 2):
                await handlers.handle_slot_selection(
                    self.message,
                    {"action": "replace_slot", "year": 2026, "month": 10},
                    f"{slot_no}. date",
                )
                keyboard = self.message.answer.call_args.kwargs["reply_markup"]
                labels = {button.text for row in keyboard.keyboard for button in row}
                self.assertIn("Алексей Б.", labels)
                self.assertIn("Махмуд Х.", labels)

    async def test_sunday_edit_changes_the_special_minister(self):
        state = {
            "action": "replace_people", "year": 2026, "month": 10,
            "slot_no": 2, "selected": [],
        }
        handlers.pending_actions[self.user_id] = state
        with patch.object(handlers, "get_saved_schedule", new_callable=AsyncMock, return_value=self.saved), patch.object(
            handlers, "load_settings", new_callable=AsyncMock, return_value=self.settings
        ), patch.object(
            handlers, "replace_slot_participants", new_callable=AsyncMock, return_value=True
        ) as replace, patch.object(handlers, "show_schedule", new_callable=AsyncMock):
            await handlers.handle_replace_people(self.message, state, "Алексей Б.")
            await handlers.handle_replace_people(self.message, state, "Махмуд Х.")
            await handlers.handle_replace_people(self.message, state, "Андрей К.")
            await handlers.handle_replace_people(self.message, state, "✅ Готово")

        replace.assert_awaited_once_with(2026, 10, 2, ["Андрей К."], minister_name="Махмуд Х.")


if __name__ == "__main__":
    unittest.main()
