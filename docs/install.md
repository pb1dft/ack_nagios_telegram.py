# Installation

Tested on AlmaLinux 10 (Python 3.12); any EL9/EL10 or other Linux with systemd and
Python ≥ 3.10 works the same way.

## 1. Create the bot

1. Talk to [@BotFather](https://t.me/BotFather), `/newbot`, and keep the token.
2. Add the bot to the group (or private chat) that should receive the alerts.
3. Later, once the bot runs, send `/chatinfo` in that chat to get the chat id and
   `/info` to get your own user id / username.

## 2. Packages and Python environment

The bot needs python-telegram-bot 22; the notifier only needs `requests`.

```sh
dnf install python3 python3-requests python3-systemd

# venv for the bot (system site packages for requests / systemd journal)
python3 -m venv --system-site-packages /opt/nagios-telegram
/opt/nagios-telegram/bin/pip install 'python-telegram-bot>=22,<23'
```

`python3-systemd` is optional: without it the bot logs to stdout/stderr only (which
systemd also captures). `daemonize` is only needed when you run the bot without `-f`.

## 3. Install the scripts

```sh
install -m 0755 ack_nagios_telegram.py /usr/local/sbin/ack_nagios_telegram
install -m 0755 nagios_to_telegram.py  /usr/lib64/nagios/plugins/nagios_to_telegram.py
```

Edit `/usr/local/sbin/ack_nagios_telegram`:

| Setting        | Meaning                                                       | Default |
|----------------|---------------------------------------------------------------|---------|
| `userlist`     | Telegram usernames that may send `!ack`, `!on`, `!off`        | `['user1', 'user2']` |
| `command_file` | Nagios external command file (also `-c <file>`)               | `/var/spool/nagios/cmd/nagios.cmd` |
| `token_file`   | file with the bot token (also `-t <file>`)                    | `/etc/nagios-telegram/ack-bot.token` |

## 4. Bot token

The token is never stored in the script:

```sh
install -d -m 0750 -o root -g nagios /etc/nagios-telegram
install -m 0400 -o nagios -g nagios /dev/null /etc/nagios-telegram/ack-bot.token
vi /etc/nagios-telegram/ack-bot.token      # paste the token, one line
```

The file must be readable by the user the service runs as (`nagios` below).

## 5. systemd service

```sh
install -m 0644 ack_nagios_telegram.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now ack_nagios_telegram
journalctl -u ack_nagios_telegram -f          # expect "Application started"
```

The service runs the bot in the foreground (`-f`, `Type=simple`). It runs as `nagios`
because that user may write the Nagios command file; any user in the group that owns
`nagios.cmd` works.

Only **one** process may poll a bot token at a time: stop any other instance (also a
test run) before starting the service, or Telegram answers with a `Conflict` error.

## 6. Nagios

See [nagios.md](nagios.md) for the notification commands, the contact definition and
the external command file.

## Upgrading from the python-telegram-bot 13 version

The 1.x script (python-telegram-bot 13, `twx.botapi` notifier) changed in these ways:

* python-telegram-bot ≥ 20 is required; 13.x, tornado, APScheduler, cachetools and
  twx.botapi are no longer needed and can be removed.
* The token moved from `bot_token = '...'` in the script to a token file (`-t`).
* The service now uses `Type=simple` with `-f`; remove `PIDFile=` and the
  `Type=forking` line from any local override.
* `nagios_to_telegram.py` keeps the same arguments, so Nagios command definitions do
  not change. It now exits with 1 when Telegram rejects a message.

## Tests

```sh
uv run pytest
```
No network or token is needed; see the README.
