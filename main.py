import os
import threading
import time
from flask import Flask
import telebot

BOT_TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

active_status = {}
target_users = {}

CUSTOM_LINES = [
    ဟျောင့်မအေလိုး မင်းဆရာကိုစော်ကားလိုက်တာလား
    အခု့ကစပြီးမင်းစကာနဲ့မင်းကိုငရဲခန်းဖြစ်အောင်လုပ်ပေးမယ်
]


@app.route("/")
def home():
  return "Bot is alive!"


def run_web():
  port = int(os.environ.get("PORT", 10000))
  app.run(host="0.0.0.0", port=port)


def spam_worker(chat_id, target_msg, target_name):
  max_count = 80
  count = 0
  while active_status.get(chat_id, False) and count < max_count:
    count += 1
    line = CUSTOM_LINES[(count - 1) % len(CUSTOM_LINES)]
    try:
      if target_msg:
        bot.reply_to(target_msg, f"{target_name} - {line} #{count}")
      else:
        bot.send_message(chat_id, f"{line} #{count}")
    except Exception:
      break
    time.sleep(1.5)
  active_status[chat_id] = False


@bot.message_handler(commands=["start"])
def send_welcome(message):
  bot.reply_to(
      message,
      '' Eliyan Botနဲ့စတင်ကြမ်းနိုင်ပီ! /id , /သတ်စမ်း , /ပေးနားတယ် , /ကန်ထုတ်လိုက် , /စကားအရမ်းများတယ် တို့ စမ်းသုံးနိုင်ပါတယ်။",
  )


@bot.message_handler(commands=["id"])
def get_id(message):
  if message.reply_to_message:
    u = message.reply_to_message.from_user
    bot.reply_to(
        message,
        f"Name: {u.first_name}\nUser ID: `{u.id}`",
        parse_mode="Markdown",
    )
  else:
    bot.reply_to(
        message,
        f"Your ID: `{message.from_user.id}`\nChat ID: `{message.chat.id}`",
        parse_mode="Markdown",
    )


@bot.message_handler(commands=["go", "attack"])
def cmd_go(message):
  chat_id = message.chat.id
  active_status[chat_id] = True
  target_msg = message.reply_to_message
  target_name = target_msg.from_user.first_name if target_msg else ""

  threading.Thread(
      target=spam_worker, args=(chat_id, target_msg, target_name), daemon=True
  ).start()


@bot.message_handler(commands=["stop", "stopall"])
def cmd_stop(message):
  active_status[message.chat.id] = False
  bot.send_message(message.chat.id, "ရပ်လိုက်ပြီ။")


@bot.message_handler(commands=["ban"])
def cmd_ban(message):
  if not message.reply_to_message:
    return bot.reply_to(message, "Ban မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
  try:
    bot.ban_chat_member(
        message.chat.id, message.reply_to_message.from_user.id
    )
    bot.reply_to(message, "ကန်ထုတ် လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(commands=["unban"])
def cmd_unban(message):
  if not message.reply_to_message:
    return bot.reply_to(message, "Unban မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
  try:
    bot.unban_chat_member(
        message.chat.id, message.reply_to_message.from_user.id
    )
    bot.reply_to(message, "Ban ဖြည်လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(commands=["mute"])
def cmd_mute(message):
  if not message.reply_to_message:
    return bot.reply_to(message, "Mute မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
  try:
    bot.restrict_chat_member(
        message.chat.id,
        message.reply_to_message.from_user.id,
        can_send_messages=False,
    )
    bot.reply_to(message, "Mute လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(commands=["unmute"])
def cmd_unmute(message):
  if not message.reply_to_message:
    return bot.reply_to(message, "Unmute မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
  try:
    bot.restrict_chat_member(
        message.chat.id,
        message.reply_to_message.from_user.id,
        can_send_messages=True,
    )
    bot.reply_to(message, "အကိုက်သန်တဲ့ခွေး ပြန်ကိုက်ဖို့ ဖွင့်ပြုလိုက်ပီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


if __name__ == "__main__":
  threading.Thread(target=run_web, daemon=True).start()
  bot.infinity_polling(skip_pending=True)
