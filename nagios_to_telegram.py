#!/usr/bin/python3
# Nagios notification via Telegram: Bot API sendMessage with requests (RPM).
# Same arguments and message format as the old twx.botapi version.

import argparse
import sys

import requests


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


def send_notification(token, user_id, message):
    # Keep the last message on disk (debugging, as before)
    try:
        with open("/tmp/nagios_msg.txt", "w") as f:
            f.write(message)
    except Exception as e:
        print(f"Failed to write message to disk: {e}")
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
