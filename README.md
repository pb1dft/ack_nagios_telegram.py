# ack_nagios_telegram.py
Telegram bot to acknowledge Nagios problems, plus a Nagios notification command that
sends alerts to Telegram.

* `ack_nagios_telegram.py` – the bot (python-telegram-bot 22). Reply to a problem message
  with `!ack <comment>`, send `!on` / `!off` to enable / disable notifications,
  `/help`, `/info`, `/chatinfo`.
* `nagios_to_telegram.py` – Nagios notification command (Bot API `sendMessage` via `requests`).

## Install (EL9/EL10, e.g. AlmaLinux)
```sh
dnf install python3 python3-requests python3-systemd
python3 -m venv --system-site-packages /opt/nagios-telegram
/opt/nagios-telegram/bin/pip install 'python-telegram-bot>=22,<23'
install -m 0755 ack_nagios_telegram.py /usr/local/sbin/ack_nagios_telegram
install -m 0755 nagios_to_telegram.py /usr/lib64/nagios/plugins/nagios_to_telegram.py
install -d -m 0750 -g nagios /etc/nagios-telegram
install -m 0400 -o nagios /dev/null /etc/nagios-telegram/ack-bot.token   # then put the bot token in it
install -m 0644 ack_nagios_telegram.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now ack_nagios_telegram
```
Edit `userlist` (and `command_file` if needed) in the bot first.

## Nagios command example
```
define command {
  command_name  notify-service-by-telegram
  command_line  /usr/lib64/nagios/plugins/nagios_to_telegram.py --token $USER5$ --object_type service --contact "$CONTACTPAGER$" --notificationtype "$NOTIFICATIONTYPE$" --servicestate "$SERVICESTATE$" --hostname "$HOSTNAME$" --servicedesc "$SERVICEDESC$" --ackcomment "$SERVICEACKCOMMENT$" --author "$SERVICEACKAUTHOR$" --output "$SERVICEOUTPUT$"
}
```
Keep the token in `resource.cfg` (`$USER5$=...`), not in the command definition.

## Tests
Tests run with [uv](https://docs.astral.sh/uv/) (Python version in `.python-version`):
```sh
uv run pytest
```
They need no network or bot token: the bot is driven through a real
python-telegram-bot `Application` with a fake Telegram HTTP layer, and
`requests.post` is mocked for the notifier.
