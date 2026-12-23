"""Chat message -> Nagios external command (pure function, no Telegram)."""
import pytest

T = 1766520000

CASES = [
    pytest.param("!ack working on it",
                 "\U0001F525 ns1.example.org/PowerDNS Recursor: CRITICAL - no answer", "Ann",
                 ("[%d] ACKNOWLEDGE_SVC_PROBLEM;ns1.example.org;PowerDNS Recursor;2;1;0;Ann;working on it\n" % T, None),
                 id="service-ack"),
    pytest.param("!ack disk", "\u26A0 web1.example.org/Disk /var: WARNING - 81% used", "Ann",
                 ("[%d] ACKNOWLEDGE_SVC_PROBLEM;web1.example.org;Disk /var;2;1;0;Ann;disk\n" % T, None),
                 id="service-with-slash-in-name"),
    pytest.param("!ack power", "\U0001F525 srv1.example.org (192.0.2.14): PING CRITICAL - Packet loss = 100%", "Ann",
                 ("[%d] ACKNOWLEDGE_HOST_PROBLEM;srv1.example.org;1;1;0;Ann;power\n" % T, None),
                 id="host-ack"),
    pytest.param("!ack x", "text without host or service", "Ann", (None, "Could not determine type!"),
                 id="unknown-type"),
    pytest.param("!ack x", None, "Ann", (None, "Reply to the original problem message with !ack <comment>"),
                 id="ack-without-reply"),
    pytest.param("!on", None, "Ann", ("[%d] ENABLE_NOTIFICATIONS;%d\n" % (T, T), "Notifications ENABLED by\nAnn"),
                 id="notifications-on"),
    pytest.param("!off", None, "Ann", ("[%d] DISABLE_NOTIFICATIONS;%d\n" % (T, T), "Notifications DISABLED by\nAnn"),
                 id="notifications-off"),
    pytest.param("hello", None, "Ann", (None, None), id="ignored"),
]


@pytest.mark.parametrize("text,reply,first_name,expected", CASES)
def test_build_command(bot, text, reply, first_name, expected):
    assert bot.build_command(text, reply, first_name, now=T) == expected


def test_uses_current_time_by_default(bot, monkeypatch):
    monkeypatch.setattr(bot.time, "time", lambda: 42.9)
    assert bot.build_command("!on", None, "Ann") == ("[42] ENABLE_NOTIFICATIONS;42\n", "Notifications ENABLED by\nAnn")
