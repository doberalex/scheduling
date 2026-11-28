import runpy
import sys
import types
import unittest
from unittest.mock import patch


class RunLifecycleTests(unittest.TestCase):
    def test_normal_polling_shutdown_does_not_restart(self):
        bot_module = types.ModuleType("app.bot")
        bot_module.main = lambda: None

        with patch.dict(sys.modules, {"app.bot": bot_module}):
            with patch("asyncio.run", side_effect=[None, KeyboardInterrupt()]) as run:
                runpy.run_path("run.py", run_name="__main__")

        run.assert_called_once()

    def test_error_still_restarts_after_delay(self):
        bot_module = types.ModuleType("app.bot")
        bot_module.main = lambda: None

        with patch.dict(sys.modules, {"app.bot": bot_module}):
            with patch("asyncio.run", side_effect=RuntimeError("polling failed")):
                with patch("traceback.print_exc"):
                    with patch("time.sleep") as sleep:
                        with patch("os.execv", side_effect=KeyboardInterrupt) as execv:
                            with self.assertRaises(KeyboardInterrupt):
                                runpy.run_path("run.py", run_name="__main__")

        sleep.assert_called_once_with(30)
        execv.assert_called_once()
