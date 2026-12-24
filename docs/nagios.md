# Nagios configuration

## External commands

The bot acknowledges problems and switches notifications by writing Nagios external
commands. In `nagios.cfg`:

```
check_external_commands=1
command_file=/var/spool/nagios/cmd/nagios.cmd
```

The service user (default `nagios`) needs write access to that file.

Commands the bot writes:

| Chat message                          | Nagios command |
|---------------------------------------|----------------|
| reply `!ack <comment>` to a service alert | `ACKNOWLEDGE_SVC_PROBLEM;<host>;<service>;2;1;0;<first name>;<comment>` (sticky, notify, not persistent) |
| reply `!ack <comment>` to a host alert    | `ACKNOWLEDGE_HOST_PROBLEM;<host>;1;1;0;<first name>;<comment>` |
| `!off`                                | `DISABLE_NOTIFICATIONS` |
| `!on`                                 | `ENABLE_NOTIFICATIONS` |

The bot recognises the alert by the format `nagios_to_telegram.py` sends:
`<icon> <host>/<service>: <output>` for services and `<icon> <host> (<address>): <output>`
for hosts.

## Token

Keep the bot token out of the object configuration: put it in `resource.cfg`

```
$USER5$=123456789:AA...
```

and make sure `resource.cfg` is readable only by root and the Nagios user.

## Notification commands

```
define command {
    command_name    notify-host-by-telegram
    command_line    /usr/lib64/nagios/plugins/nagios_to_telegram.py --token $USER5$ --object_type host --contact "$CONTACTPAGER$" --notificationtype "$NOTIFICATIONTYPE$" --hoststate "$HOSTSTATE$" --hostname "$HOSTNAME$" --hostaddress "$HOSTADDRESS$" --ackcomment "$HOSTACKCOMMENT$" --author "$HOSTACKAUTHOR$" --output "$HOSTOUTPUT$"
}

define command {
    command_name    notify-service-by-telegram
    command_line    /usr/lib64/nagios/plugins/nagios_to_telegram.py --token $USER5$ --object_type service --contact "$CONTACTPAGER$" --notificationtype "$NOTIFICATIONTYPE$" --servicestate "$SERVICESTATE$" --hostname "$HOSTNAME$" --servicedesc "$SERVICEDESC$" --ackcomment "$SERVICEACKCOMMENT$" --author "$SERVICEACKAUTHOR$" --output "$SERVICEOUTPUT$"
}
```

## Contact

The Telegram chat id goes in the contact's `pager` field (`/chatinfo` in the chat shows
it; group ids are negative):

```
define contact {
    contact_name                    telegram
    alias                           Telegram group
    pager                           -1001234567890
    host_notification_commands      notify-host-by-telegram
    service_notification_commands   notify-service-by-telegram
    host_notification_period        24x7
    service_notification_period     24x7
    host_notification_options       d,u,r,f,s
    service_notification_options    w,u,c,r,f,s
}
```

## Testing the notifier by hand

```sh
sudo -u nagios /usr/lib64/nagios/plugins/nagios_to_telegram.py \
    --token "$(cat /path/to/token)" --object_type service --contact <chat id> \
    --notificationtype PROBLEM --servicestate CRITICAL \
    --hostname test.example.org --servicedesc "Test" --output "test message"
echo $?      # 0 = sent, 1 = Telegram rejected it (reason is printed)
```

The last message sent is also kept in `/var/spool/nagios/telegram_last_message.txt` (mode 0600,
never written through a symlink; set `LAST_MESSAGE_FILE` in the script to move it). If that
directory doesn't exist, the message is still sent.
