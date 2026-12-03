import os
import random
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
    "အခုမှဘာကိုကြောက်ပါပြီလဲ",
    "ဖာသယ်မသား ဇီဝင်ချွေပလိုက်မယ်",
    "အဲ့တော့မင်းအမေပြန်လိုးပြတော့မလို့လား",
    "အခုကတည်းက ငါ့ကိုဖားရင် အနေစားချောင်မယ်",
    "ဝက်စလိုး ရုပ်ဆိုး",
    "ဟျောင့်ပိုလီယိုဆို ဗျာဗျာလိုထူး",
    "တောဝက်မီးဖုတ် မင်းအမေစောက်ဖုတ်",
    "လိပ်ကြီး ဟော့ ဟော့",
    "မအေလိုးလား",
    "1 2 3 ဆိုတာနဲ့ ကိုမေကိုဂျွန်းထိုးလိုးပြစ်",
    "ကျက်ထားတာတွေအကုန်ချရေးပြစ်",
    "သွေးရူးသွေးတမ်းနဲ့ဘာတွေ ပွတ်ချိတ် ကိုက်နေတာလဲ",
    "ရူပါလန်းလို့ ဆရာEliyanBotကို အတုခိုးချင်စိတ်ဖြ",
    "အရမ်းနှေးနေတယ် လက်ကို speed ထပ်တိုးပီးရေး",
    "ဂုတ်ချိုးလိုးပစ်မယ်",
    "အောက်ဆွဲခွေးသာသာကောင်တွေက",
    "ဖာသယ်မသား",
    "မင်းအမေဖာသယ်မကိုမှားစားမိရင်တောင်လက်ညှိုးထိုး",
    "ရည်ရွယ်ချက်ရှိရှိမင်းအမေကိုချစ်တယ်",
    "မလိမ်ဘူး မင်းတကယ်ရုပ်ဆိုးတယ်",
    "အသုံးမကျတဲ့ကောင်",
    "ပါရမီပါမလာဘူးလား မြန်မြန်ရေးစမ်း",
    "လိပ်လိုးခံရသလို အီစီအီစီလာရေးမနေနဲ့ မြန်မြန်ရေး",
    "မအေလိုးဆရာEliyanကို ကိုးကွယ်ချင်စိတ်တွေရင်",
    "မသနားဘူးအဲ့တိုင်းရုန်းနေ",
    "ရိုက်ဖားရေ ဘယ်လိုရုန်းမလဲကြည့်နေတယ်",
    "ငါ့ကိုဖားလိုက်ရင် အလျော့ပေးမယ်",
    "ဒူဝံကြယ်တွေလွတ်တယ် မင်းအမေငါလိုး",
    "ဂမိုင်းဂဒိုက်နဲ့ မှိုင်းမိသွားပီ ဒါကြောင့်မင်းအမေကိုငါ",
    "ဖာသယ်မသားလို့ခေါ်ရင်ထူးပစ်",
    "ဟျောင့်ဖာပိန်းမသား",
    "မအေလိုးတပည့်သေပြီလား",
    "ချဉ်ဖက်ရေ ဒီထက်စောက်သုံးကျအောင်ရေးပါဟ",
    "ခွေးခွေးခွေး မင်းဟာခွေး ငါလိုးမခွေး စောက်ခွေး",
]


@app.route("/")
def home():
  return "Bot is alive!"


def run_web():
  port = int(os.environ.get("PORT", 10000))
  app.run(host="0.0.0.0", port=port)


def spam_worker(chat_id, target_msg, target_name):
  max_count = 85
  count = 0
  while active_status.get(chat_id, False) and count < max_count:
    count += 1
    line = random.choice(CUSTOM_LINES)
    try:
      if target_msg:
        bot.reply_to(target_msg, f"{target_name} - {line}")
      else:
        bot.send_message(chat_id, f"{line}")
    except telebot.apihelper.ApiTelegramException as e:
      wait_sec = (
          getattr(e, "result_json", {})
          .get("parameters", {})
          .get("retry_after", 5)
      )
      time.sleep(wait_sec + 1)
      continue
    except Exception:
      time.sleep(2)
      continue
    time.sleep(1.2)
  active_status[chat_id] = False


@bot.message_handler(commands=["start"])
def send_welcome(message):
  bot.reply_to(
      message,
      "Eliyan Bot အလုပ်လုပ်နေပါပြီ! /id , /နင်းလိုက်စမ်း , /တော်ပြီ , /ban , /mute တို့ စမ်းသုံးနိုင်ပါတယ်။",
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


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and m.text.strip().split()[0].split("@")[0] == "/နင်းလိုက်စမ်း"
    )
)
def cmd_go(message):
  chat_id = message.chat.id
  active_status[chat_id] = True
  target_msg = message.reply_to_message
  target_name = target_msg.from_user.first_name if target_msg else ""

  threading.Thread(
      target=spam_worker, args=(chat_id, target_msg, target_name), daemon=True
  ).start()


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and m.text.strip().split()[0].split("@")[0] == "/တော်ပြီ"
    )
)
def cmd_stop(message):
  active_status[message.chat.id] = False
  bot.send_message(message.chat.id, "ဟုတ်ကဲ့ဆရာ။")


@bot.message_handler(commands=["ban"])
def cmd_ban(message):
  if not message.reply_to_message:
    return bot.reply_to(message, "Ban မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
  try:
    bot.ban_chat_member(
        message.chat.id, message.reply_to_message.from_user.id
    )
    bot.reply_to(message, "ဒီနယ်ပယ်နဲ့မတန်လို့ကန်ထုတ်တာကွာ ကန်ထုတ်ပလိုက်ပါပြီ။")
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
    bot.reply_to(message, "​မမကိုချစ်လို့ဖြည်ပေးတာ။")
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
    bot.reply_to(message, "ဟောင်လို့ရပြီ။")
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
    bot.reply_to(message, "ဟောင်လို့ရပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


if __name__ == "__main__":
  threading.Thread(target=run_web, daemon=True).start()
  bot.infinity_polling(skip_pending=True)
