#!/usr/bin/python3
# Nagios notification via Telegram: Bot API sendMessage with requests (RPM).
# Same arguments and message format as the old twx.botapi version.

import argparse
import os
import sys

import requests

# Copy of the last message sent, for debugging. In a directory only the nagios user can write
# (not /tmp): a fixed name in a world-writable directory could be replaced by a symlink.
LAST_MESSAGE_FILE = '/var/spool/nagios/telegram_last_message.txt'


def parse_args():
    parser = argparse.ArgumentParser(description='Nagios notification via Telegram')
    parser.add_argument('-t', '--token', nargs='?', required=True)
    parser.add_argument('-o', '--object_type', nargs='?', required=True)
    parser.add_argument('--contact', nargs='?', required=True)
    parser.add_argument('--notificationtype', nargs='?')
    parser.add_argument('--hoststate', nargs='?')
    parser.add_argument('--hostname', nargs='?')
    parser.add_argument('--hostaddress', nargs='?')
    parser.add_argument('--servicestate', nargs='?')
    parser.add_argument('--servicedesc', nargs='?')
    parser.add_argument('--ackcomment', nargs='?')
    parser.add_argument('--author', nargs='?')
    parser.add_argument('--output', nargs='?')
    return parser.parse_args()


def save_last_message(message, path=None):
    """Keep the last message for debugging: mode 0600, never written through a symlink."""
    path = path or LAST_MESSAGE_FILE
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    except OSError as e:
        print('Not keeping the last message in %s: %s' % (path, e.strerror))
        return False
    with os.fdopen(fd, 'w') as f:
        os.fchmod(f.fileno(), 0o600)
        f.write(message)
    return True


def send_notification(token, user_id, message):
    save_last_message(message)
    try:
        r = requests.post('https://api.telegram.org/bot%s/sendMessage' % token,
                          data={'chat_id': user_id, 'text': message}, timeout=15)
        result = r.json()
    except (requests.RequestException, ValueError) as e:
        print('Telegram request failed: %s' % e.__class__.__name__)
        return False
    if not result.get('ok'):
        print('Telegram API error: %s' % result.get('description'))
        return False
    return True


def host_notification(args):
    state = ''
    if args.notificationtype == 'ACKNOWLEDGEMENT':
        state = u'\U0001F515 '
        args.output = '\nAcknowledged by: %s\n%s' % (args.author, args.ackcomment)
    elif args.hoststate == 'UP':
        state = u'\U00002705 '
    elif args.hoststate == 'DOWN':
        state = u'\U0001F525 '
    elif args.hoststate == 'UNREACHABLE':
        state = u'\U00002753 '
    return "%s%s (%s): %s" % (state, args.hostname, args.hostaddress, args.output)


def service_notification(args):
    state = ''
    if args.notificationtype == 'ACKNOWLEDGEMENT':
        state = u'\U0001F515 '
        args.output = '\nAcknowledged by: %s\n%s' % (args.author, args.ackcomment)
    elif args.servicestate == 'OK':
        state = u'\U00002705 '
    elif args.servicestate == 'WARNING':
        state = u'\U000026A0 '
    elif args.servicestate == 'CRITICAL':
        state = u'\U0001F525 '
    elif args.servicestate == 'UNKNOWN':
        state = u'\U00002753 '
    return "%s%s/%s: %s" % (state, args.hostname, args.servicedesc, args.output)


def main():
    args = parse_args()
    user_id = int(args.contact)
    if args.object_type == 'host':
        message = host_notification(args)
    elif args.object_type == 'service':
        message = service_notification(args)
    else:
        sys.exit('unknown object_type %s' % args.object_type)
    sys.exit(0 if send_notification(args.token, user_id, message) else 1)


if __name__ == '__main__':
    main()
