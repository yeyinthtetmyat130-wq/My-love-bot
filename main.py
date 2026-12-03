import os
import threading
from flask import Flask
import telebot

BOT_TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# State tracking
active_status = {}
target_users = {}


@app.route("/")
def home():
  return "Bot is alive!"


def run_web():
  port = int(os.environ.get("PORT", 10000))
  app.run(host="0.0.0.0", port=port)


# /start & /id
@bot.message_handler(commands=["start"])
def send_welcome(message):
  bot.reply_to(
      message,
      "Bot အလုပ်လုပ်နေပါပြီ! /id , /go , /stop , /ban , /mute တို့ စမ်းသုံးနိုင်ပါတယ်။",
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


# /go & /stop
@bot.message_handler(commands=["go", "attack"])
def cmd_go(message):
  active_status[message.chat.id] = True
  if message.reply_to_message:
    name = message.reply_to_message.from_user.first_name
    bot.reply_to(message.reply_to_message, f"{name} ကို စတင်ပြီ!")
  else:
    bot.send_message(message.chat.id, "စတင်ပြီ! (/stop နဲ့ ရပ်နိုင်တယ်)")


@bot.message_handler(commands=["stop", "stopall"])
def cmd_stop(message):
  active_status[message.chat.id] = False
  bot.send_message(message.chat.id, "ရပ်လိုက်ပြီ။")


# Admin commands: /ban, /unban, /mute, /unmute
@bot.message_handler(commands=["ban"])
def cmd_ban(message):
  if not message.reply_to_message:
    return bot.reply_to(message, "Ban မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
  try:
    bot.ban_chat_member(
        message.chat.id, message.reply_to_message.from_user.id
    )
    bot.reply_to(message, "Ban လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ (Bot ကို Admin ပေးထားရဲ့လား စစ်ပါ): {e}")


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
    bot.reply_to(message, "Mute ဖြည်လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


if __name__ == "__main__":
  threading.Thread(target=run_web, daemon=True).start()
  bot.infinity_polling(skip_pending=True)
