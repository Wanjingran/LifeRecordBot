import threading
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import bot
from telegram.error import NetworkError


def test_proxy_monitor_reconnects_only_on_change():
    app = SimpleNamespace(bot_data={"telegram_proxy": "old"}, stop_running=lambda: stops.append(True))
    context = SimpleNamespace(application=app)
    stops = []
    with patch.object(bot, "current_telegram_proxy", return_value="old"):
        coroutine = bot.ptb_proxy_monitor(context)
        try:
            coroutine.send(None)
        except StopIteration:
            pass
    assert not stops
    with patch.object(bot, "current_telegram_proxy", return_value="new"):
        coroutine = bot.ptb_proxy_monitor(context)
        try:
            coroutine.send(None)
        except StopIteration:
            pass
    assert stops == [True]
    assert app.bot_data["reconnect_for_proxy"] is True


def test_scheduled_weather_runs_outside_data_lock():
    lock_checked = []

    def weather(*args):
        def probe():
            acquired = bot.DATA_LOCK.acquire(timeout=1)
            lock_checked.append(acquired)
            if acquired:
                bot.DATA_LOCK.release()
        thread = threading.Thread(target=probe)
        thread.start()
        thread.join()
        return "weather"

    config = {"default_city": "test"}
    with patch.object(bot, "read_state", return_value={}), \
         patch.object(bot, "daily_report_targets", return_value=[1]), \
         patch.object(bot, "report_time_in_window", return_value=True), \
         patch.object(bot, "weather_answer", side_effect=weather), \
         patch.object(bot, "dispatch_due_reminders"), \
         patch.object(bot, "dispatch_daily_reports") as reports, \
         patch.object(bot, "dispatch_goal_reminders"), \
         patch.object(bot, "sync_sqlite_records"):
        bot.run_scheduled_dispatch(config, "token")
    assert lock_checked == [True]
    assert reports.call_args.args[1]["_scheduled_weather"] == "weather"


def test_startup_retries_with_updated_proxy_without_dropping_updates():
    first = MagicMock()
    first.bot_data = {}
    first.run_polling.side_effect = NetworkError("offline")
    second = MagicMock()
    second.bot_data = {}
    builder = MagicMock()
    builder.token.return_value = builder
    builder.proxy.return_value = builder
    builder.get_updates_proxy.return_value = builder
    builder.build.side_effect = [first, second]
    with patch("telegram.ext.Application.builder", return_value=builder), \
         patch.object(bot, "current_telegram_proxy", side_effect=["", "http://127.0.0.1:7890"]), \
         patch.object(bot.time, "sleep") as sleep:
        assert bot.run_modern_telegram({}, "test-token") is True
    sleep.assert_called_once_with(15)
    builder.proxy.assert_called_once_with("http://127.0.0.1:7890")
    assert second.run_polling.call_args.kwargs["drop_pending_updates"] is False
    assert second.run_polling.call_args.kwargs["close_loop"] is False
