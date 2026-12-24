# ack_nagios_telegram.py

[![Tests](https://github.com/pb1dft/ack_nagios_telegram.py/actions/workflows/tests.yml/badge.svg)](https://github.com/pb1dft/ack_nagios_telegram.py/actions/workflows/tests.yml)

Nagios alerts in Telegram, and acknowledging them from the chat.

* **`nagios_to_telegram.py`** – Nagios notification command. Sends host and service
  alerts to a Telegram chat through the Bot API (`requests`).
* **`ack_nagios_telegram.py`** – Telegram bot (python-telegram-bot 22). Reply to an alert
  with `!ack <comment>` to acknowledge it in Nagios.

## Bot commands

| Message                | Effect |
|------------------------|--------|
| reply `!ack <comment>` | acknowledge the host or service problem of the replied-to alert |
| `!off` / `!on`         | disable / enable all Nagios notifications |
| `/info`                | your Telegram user id and username |
| `/chatinfo`            | the chat name and id (for the Nagios contact) |
| `/help`                | short help |

Only users in `userlist` may send `!ack`, `!on` and `!off`.

## Documentation

* [Installation](docs/install.md) – packages, venv, token file, systemd service,
  upgrading from the python-telegram-bot 13 version
* [Nagios configuration](docs/nagios.md) – external commands, notification commands,
  contact, token in `resource.cfg`, testing the notifier

## Requirements

* Python ≥ 3.10
* bot: `python-telegram-bot>=22,<23` (optional: `systemd-python` / `python3-systemd`
  for journal logging, `daemonize` when not running in the foreground)
* notifier: `requests`

## Tests

Tests run with [uv](https://docs.astral.sh/uv/) (Python version in `.python-version`):

```sh
uv run pytest
```

They need no network or bot token: the bot is driven through a real
python-telegram-bot `Application` with a fake Telegram HTTP layer, and
`requests.post` is mocked for the notifier.

GitHub Actions runs the tests on Python 3.10–3.14 for every push to `main` and
every pull request ([`.github/workflows/tests.yml`](.github/workflows/tests.yml)).
Dependabot ([`.github/dependabot.yml`](.github/dependabot.yml)) opens weekly pull requests
for new GitHub Actions versions and Python dependency updates in `uv.lock`.

### Dependency audit

[pip-audit](https://github.com/pypa/pip-audit) checks the runtime dependencies,
exactly as locked in `uv.lock`, against known vulnerabilities
([`.github/workflows/audit.yml`](.github/workflows/audit.yml)). It runs on every
push to `main`, every pull request and daily, and must pass before a pull
request can be merged. To run it locally:

```sh
uv export --frozen --no-dev --no-emit-project -o requirements-audit.txt
uv run pip-audit -r requirements-audit.txt --require-hashes --disable-pip --strict
```

If it fails, update the affected package in `uv.lock` (`uv lock --upgrade-package <name>`).

## Security

Found a security problem? Please report it privately, see
[SECURITY.md](SECURITY.md).

## License

GPL-3.0, see [LICENSE](LICENSE).
