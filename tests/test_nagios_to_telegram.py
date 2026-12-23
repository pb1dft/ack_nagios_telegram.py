"""Nagios notification command: message format and Bot API call (requests mocked)."""
import argparse

import pytest
import requests


def ns(**kw):
    base = dict(notificationtype="PROBLEM", hoststate=None, hostname="srv1.example.org",
                hostaddress="192.0.2.14", servicestate=None, servicedesc="DNS",
                ackcomment=None, author=None, output="out")
    base.update(kw)
    return argparse.Namespace(**base)


@pytest.mark.parametrize("state,icon", [("UP", "\u2705 "), ("DOWN", "\U0001F525 "), ("UNREACHABLE", "\u2753 ")])
def test_host_message(notifier, state, icon):
    assert notifier.host_notification(ns(hoststate=state)) == icon + "srv1.example.org (192.0.2.14): out"


@pytest.mark.parametrize("state,icon", [("OK", "\u2705 "), ("WARNING", "\u26A0 "),
                                        ("CRITICAL", "\U0001F525 "), ("UNKNOWN", "\u2753 ")])
def test_service_message(notifier, state, icon):
    assert notifier.service_notification(ns(servicestate=state)) == icon + "srv1.example.org/DNS: out"


def test_ack_message(notifier):
    msg = notifier.service_notification(ns(notificationtype="ACKNOWLEDGEMENT", author="Ann", ackcomment="on it"))
    assert msg == "\U0001F515 srv1.example.org/DNS: \nAcknowledged by: Ann\non it"


def test_messages_match_bot_parser(bot, notifier):
    """What the notifier sends must be parseable by the bot's !ack handler."""
    svc = notifier.service_notification(ns(servicestate="CRITICAL"))
    host = notifier.host_notification(ns(hoststate="DOWN"))
    assert "ACKNOWLEDGE_SVC_PROBLEM;srv1.example.org;DNS;" in bot.build_command("!ack x", svc, "Ann", now=1)[0]
    assert "ACKNOWLEDGE_HOST_PROBLEM;srv1.example.org;" in bot.build_command("!ack x", host, "Ann", now=1)[0]


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


@pytest.fixture
def no_disk(notifier, monkeypatch, tmp_path):
    """Keep the debug copy of the message out of /tmp."""
    real_open = open
    monkeypatch.setattr("builtins.open", lambda p, *a, **k: real_open(tmp_path / "msg.txt", *a, **k)
                        if p == "/tmp/nagios_msg.txt" else real_open(p, *a, **k))


def test_send_ok(notifier, monkeypatch, no_disk):
    calls = []
    monkeypatch.setattr(notifier.requests, "post",
                        lambda url, data, timeout: calls.append((url, data, timeout)) or FakeResponse({"ok": True}))
    assert notifier.send_notification("123:abc", 42, "hello") is True
    assert calls == [("https://api.telegram.org/bot123:abc/sendMessage", {"chat_id": 42, "text": "hello"}, 15)]


def test_send_api_error(notifier, monkeypatch, no_disk, capsys):
    monkeypatch.setattr(notifier.requests, "post",
                        lambda *a, **k: FakeResponse({"ok": False, "description": "Unauthorized"}))
    assert notifier.send_notification("bad", 42, "hello") is False
    assert "Telegram API error: Unauthorized" in capsys.readouterr().out


def test_send_network_error(notifier, monkeypatch, no_disk, capsys):
    def boom(*a, **k):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(notifier.requests, "post", boom)
    assert notifier.send_notification("123:abc", 42, "hello") is False
    assert "Telegram request failed: ConnectionError" in capsys.readouterr().out


def test_main_exit_code(notifier, monkeypatch, no_disk):
    monkeypatch.setattr(notifier.requests, "post", lambda *a, **k: FakeResponse({"ok": False, "description": "x"}))
    monkeypatch.setattr("sys.argv", ["nagios_to_telegram.py", "-t", "t", "-o", "service", "--contact", "1",
                                     "--servicestate", "OK", "--hostname", "h", "--servicedesc", "s", "--output", "o"])
    with pytest.raises(SystemExit) as e:
        notifier.main()
    assert e.value.code == 1
