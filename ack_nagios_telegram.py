#!/usr/bin/env python3
"""
vim: set expandtab tabstop=4 shiftwidth=4 softtabstop=4:

Telegram bot to acknowledge Nagios problems (python-telegram-bot >= 20).

Reply to a Nagios problem message with  !ack <comment>
Send !on / !off to enable / disable all notifications.
/help, /info, /chatinfo, /start

Before usage:
 - edit command_file (Nagios external command file) or pass -c
 - edit userlist (Telegram usernames allowed to issue commands)
 - put the bot token in a file readable only by the bot user
   (default /etc/nagios-telegram/ack-bot.token) or pass -t <file>

Usage: ack_nagios_telegram.py [-f] [-t tokenfile] [-c commandfile]
  -f  stay in the foreground (recommended under systemd, Type=simple)
      without -f the bot daemonizes itself (needs the daemonize package)
"""

import getopt
import logging
import os
import re
import sys
import time

from telegram import ForceReply, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

command_file = '/var/spool/nagios/cmd/nagios.cmd'
userlist = ['user1', 'user2']   # Telegram usernames allowed to issue commands
token_file = '/etc/nagios-telegram/ack-bot.token'
pid_dir = '/tmp'

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logging.getLogger('httpx').setLevel(logging.WARNING)   # PTB >= 20 logs every getUpdates poll via httpx
logger = logging.getLogger('ack_nagios_telegram')
try:
    from systemd import journal
    logger.addHandler(journal.JournalHandler())
except ImportError:
    pass
logger.setLevel(logging.INFO)

SVC_RE = re.compile(r'([A-Za-z0-9\.-]+)\/([A-Za-z0-9\s\.\/]+):')
HOST_RE = re.compile(r' ([A-Za-z0-9\.\-]+) \(([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\):')


def usage():
    print('use -f to stay on foreground\n-t <file> bot token file\n-c <file> nagios command file\n-h to print this help')


def build_command(text, reply_text, first_name, now=None):
    """Translate a chat message into a Nagios external command.

    Returns (command or None, reply text or None). Pure function: no I/O.
    """
    now = int(time.time()) if now is None else int(now)
    user = str(first_name)
    if re.match(r'!ack', text):
        if not reply_text:
            return None, 'Reply to the original problem message with !ack <comment>'
        comment = re.sub(r'!ack ', '', text)
        if re.search(r'\/', reply_text):
            m = SVC_RE.search(reply_text)
            if not m:
                return None, 'Failed to process!'
            return ('[%d] ACKNOWLEDGE_SVC_PROBLEM;%s;%s;2;1;0;%s;%s\n'
                    % (now, m.group(1), m.group(2), user, comment)), None
        m = HOST_RE.search(reply_text)
        if m:
            return ('[%d] ACKNOWLEDGE_HOST_PROBLEM;%s;1;1;0;%s;%s\n'
                    % (now, m.group(1), user, comment)), None
        return None, 'Could not determine type!'
    if re.match(r'!on', text):
        return '[%d] ENABLE_NOTIFICATIONS;%d\n' % (now, now), 'Notifications ENABLED by\n' + user
    if re.match(r'!off', text):
        return '[%d] DISABLE_NOTIFICATIONS;%d\n' % (now, now), 'Notifications DISABLED by\n' + user
    return None, None


def send_to_nagios(msg):
    logger.info('Received message:')
    logger.info(msg)
    logger.info('Sending command to nagios')
    with open(command_file, 'w') as f:
        f.write(msg)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user
    await update.message.reply_markdown_v2(
        fr'Hi {user.mention_markdown_v2()}\!',
        reply_markup=ForceReply(selective=True),
    )


async def info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await update.message.reply_text('Userid: %s\nUsername: %s\nFirst name: %s\nLast name: %s'
                                    % (user.id, user.username, user.first_name, user.last_name))


async def chatinfo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    await update.message.reply_text('Name: %s\nChat id: %s' % (chat.title, chat.id))


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /help is issued."""
    await update.message.reply_text('To acknowledge a problem, reply to the original problem message with '
                                    '!ack <comment>\n/info to get your user details\n/chatinfo to get the current chat info')


async def acknowledge(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    sender = message.from_user
    if str(sender.username) not in userlist:
        await message.reply_text('%s is not authorized to issue commands!' % (sender.username or sender.first_name))
        return
    reply_to = message.reply_to_message.text if message.reply_to_message else None
    cmd, answer = build_command(message.text, reply_to, sender.first_name)
    if cmd:
        try:
            send_to_nagios(cmd)
        except OSError:
            logger.exception('writing to %s failed', command_file)
            await message.reply_text('Failed to process!')
            return
    if answer:
        await message.reply_text(answer)


def read_token(path):
    with open(path) as f:
        token = f.read().strip()
    if not token:
        sys.exit('empty token file %s' % path)
    return token


def main() -> None:
    """Start the bot."""
    application = Application.builder().token(read_token(token_file)).build()
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('info', info))
    application.add_handler(CommandHandler('chatinfo', chatinfo))
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, acknowledge))
    # Runs until Ctrl-C / SIGINT / SIGTERM / SIGABRT.
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    try:
        opts, args = getopt.getopt(sys.argv[1:], 'hft:c:', ['help'])
    except getopt.GetoptError as err:
        print(str(err))
        usage()
        sys.exit(2)
    foreground = False
    for o, a in opts:
        if o == '-f':
            foreground = True
        elif o == '-t':
            token_file = a
        elif o == '-c':
            command_file = a
        elif o in ('-h', '--help'):
            usage()
            sys.exit()
    if foreground:
        main()
        sys.exit()
    from daemonize import Daemonize
    myname = os.path.basename(sys.argv[0])
    pidfile = '%s/%s.pid' % (pid_dir, myname)
    daemon = Daemonize(app=myname, pid=pidfile, action=main)
    daemon.start()
    os.remove(pidfile)
