from unittest.mock import patch

import bot


def test_weather_retries_once_after_timeout():
    with patch.object(bot, "http_json", side_effect=[TimeoutError(), {"ok": True}]) as request:
        assert bot.weather_http_json("https://example.test") == {"ok": True}
    assert [call.kwargs["timeout"] for call in request.call_args_list] == [5, 8]


def test_weather_does_not_retry_non_network_errors():
    with patch.object(bot, "http_json", side_effect=ValueError("bad data")) as request:
        try:
            bot.weather_http_json("https://example.test")
        except ValueError:
            pass
        else:
            raise AssertionError("expected bad data error")
    assert request.call_count == 1
