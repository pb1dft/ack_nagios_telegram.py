"""Full python-telegram-bot Application with a fake Telegram HTTP layer (no network)."""
import asyncio
import json

import pytest
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from telegram.request import BaseRequest


class FakeRequest(BaseRequest):
    """Answers getMe, records sendMessage."""

    def __init__(self, sent):
        self.sent = sent

    @property
    def read_timeout(self):
        return 5.0

    async def initialize(self):
        pass

    async def shutdown(self):
        pass

    async def do_request(self, url, method, request_data=None, read_timeout=None,
                         write_timeout=None, connect_timeout=None, pool_timeout=None):
        api = url.rsplit("/", 1)[-1]
        params = request_data.parameters if request_data else {}
        if api == "getMe":
            result = {"id": 1, "is_bot": True, "first_name": "AckBot", "username": "ackbot"}
        elif api == "sendMessage":
            self.sent.append(params.get("text"))
            result = {"message_id": 99, "date": 0, "chat": {"id": params["chat_id"], "type": "group"},
                      "text": params.get("text")}
        else:
            result = True
        return 200, json.dumps({"ok": True, "result": result}).encode()


def make_update(i, text, username="user1", reply=None):
    msg = {"message_id": i, "date": 0, "chat": {"id": -100, "type": "group", "title": "nagios"},
           "from": {"id": 7, "is_bot": False, "first_name": "Ann", "username": username}, "text": text}
    if text.startswith("/"):
        msg["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]
    if reply:
        msg["reply_to_message"] = {"message_id": 1, "date": 0, "chat": msg["chat"], "text": reply}
    return {"update_id": i, "message": msg}


@pytest.fixture
def run_updates(bot, tmp_path, monkeypatch):
    """Feed updates through a real Application; return (replies, nagios command file text)."""
    cmd_file = tmp_path / "nagios.cmd"
    monkeypatch.setattr(bot, "command_file", str(cmd_file))

    def run(*updates):
        sent = []

        async def main():
            app = (Application.builder().token("1:x")
                   .request(FakeRequest(sent)).get_updates_request(FakeRequest(sent)).build())
            app.add_handler(CommandHandler("help", bot.help_command))
            app.add_handler(CommandHandler("info", bot.info))
            app.add_handler(CommandHandler("chatinfo", bot.chatinfo))
            app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.acknowledge))
            await app.initialize()
            for u in updates:
                await app.process_update(Update.de_json(u, app.bot))
            await app.shutdown()

        asyncio.run(main())
        return sent, (cmd_file.read_text() if cmd_file.exists() else None)

    return run


def test_service_ack_writes_nagios_command(run_updates):
    sent, cmd = run_updates(make_update(10, "!ack on it", reply="\U0001F525 ns1.example.org/DNS: CRITICAL"))
    assert "ACKNOWLEDGE_SVC_PROBLEM;ns1.example.org;DNS;2;1;0;Ann;on it" in cmd
    assert sent == []


def test_unauthorized_user(run_updates):
    sent, cmd = run_updates(make_update(11, "!ack x", username="stranger",
                                        reply="\U0001F525 ns1.example.org/DNS: CRITICAL"))
    assert cmd is None
    assert sent == ["stranger is not authorized to issue commands!"]


def test_user_without_username_does_not_crash(run_updates):
    sent, cmd = run_updates(make_update(12, "!ack x", username=None))
    assert cmd is None and sent == ["Ann is not authorized to issue commands!"]


def test_on_off_reply(run_updates):
    sent, cmd = run_updates(make_update(13, "!off"))
    assert "DISABLE_NOTIFICATIONS" in cmd and sent == ["Notifications DISABLED by\nAnn"]


def test_commands(run_updates):
    sent, _ = run_updates(make_update(14, "/help"), make_update(15, "/info"), make_update(16, "/chatinfo"))
    assert sent[0].startswith("To acknowledge a problem")
    assert sent[1] == "Userid: 7\nUsername: user1\nFirst name: Ann\nLast name: None"
    assert sent[2] == "Name: nagios\nChat id: -100"


def test_command_file_error_is_reported(run_updates, bot, monkeypatch):
    monkeypatch.setattr(bot, "command_file", "/nonexistent/dir/nagios.cmd")
    sent, _ = run_updates(make_update(17, "!on"))
    assert sent == ["Failed to process!"]
