import os
import asyncio
from aiohttp import web
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError
from telethon.tl.functions.channels import EditAdminRequest, EditBannedRequest
from telethon.tl.types import ChatAdminRights, ChatBannedRights
from telethon.tl.functions.messages import UpdatePinnedMessageRequest
from telethon.tl.functions.phone import CreateGroupCallRequest, LeaveGroupCallRequest
from telethon.tl.functions.account import UpdateProfileRequest

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
SESSION_STRING = os.environ.get("SESSION_STRING", "")
PORT = int(os.environ.get("PORT", "10000"))

# ခွင့်ပြုထားတဲ့ Owner User ID များ
OWNER_IDS = [7739378364, 7381085230, 8706190325, 6983620307]

TROLL_DELAY = 0.6
BROADCAST_DELAY = 1.5
GHOST_DELETE_DELAY = 1.0

TROLL_MESSAGES = [
    "ကျက်ထားတာတွေအကုန်ချရေးပြစ်",
    "သွေးရူးသွေးတမ်းနဲ့ဘာတွေ ပွတ်ချိတ် ကိုက်နေတာလဲ",
    "အရမ်းနှေးနေတယ်မင်းလက်",
    "ဂုတ်ချိုးလိုးပစ်မယ်",
    "အောက်ဆွဲခွေးသာသာကောင်က",
    "ဖာသည်မသား",
    "ရည်ရွယ်ချက်ရှိရှိမင်းအမေကိုချစ်တယ်",
    "မလိမ်ဘူး မင်းတကယ်ရုပ်ဆိုးတယ်",
    "အသုံးမကျတဲ့ကောင်",
    "ပါရမီပါမလာဘူးလား မြန်မြန်ရေးစမ်း",
    "မသနားဘူးအဲ့တိုင်းရုန်းနေ",
    "ရိုက်ဖားရေ ဘယ်လိုရုန်းမလဲကြည့်နေတယ်",
    "ငါ့ကိုဖားလိုက်ရင် အလျှော့ပေးမယ်",
    "မင်းအမေငါလိုး",
    "ဂမိုင်းဂဒိုက်နဲ့ မှိုင်းမိသွားပီလား ဒါကြောင့်မင်းအမေကိုငါလိုးတယ်",
    "ဖာသည်မသားလို့ခေါ်ရင်ထူးပစ်",
    "မအေလိုးတပည့်သေပြီလား",
    "ချဉ်ဖက်ရေ ဒီထက်စောက်သုံးကျအောင်ရေးပါဟ",
    "အလင်းထက်မြန်တဲ့လက်ဆိုတာ ဒါကွ ဒါ",
    "ငါလိုးမရိုက်ဖားအမြဲတမ်းခံဘက်ကြီးဘဲမင်းက",
    "မင်းအမေငါလိုး၅၀၀ဖိုး",
    "ငါတို့လို ဖြစ်ချင် မိုးခြိမ်းပြရုံနဲ့မရဘူး မိုးကြိုးပါပစ်ချနိုင်မှရမယ်",
    "မလိမ့်တပတ်မလုပ်နဲ့မင်းကငါငေါက်လဲခံရမှာ",
    "ခြေကလိန်မ မင်းခြေထောက်တွေရိုက်ချိုးပေးရမလား",
    "မင်းငါ့လောက်မမြန်လို့စိတ်ညစ်နေတာလား",
    "မင်းအမေကိုဘယ်လိပ်မျိုးနဲ့စေ့လိုးသွားတာလည်း",
    "ငါအသိအမှတ်ပြုတာခံရဖို့မင်းစာအဲ့လောက်ကုန်းရေးပြနေတာလား",
    "ငါ everything လိုးမသားလေး forever လိုးပဲမင်းကို",
    "လက်မြောက်ပြီလားငါလိုးမသား",
    "မင်းတန်ဖိုးထားသမျှ အရာရာတိုင်းကငါ့အတွက်အမှိုက်တောင်မဖြစ်တ",
    "မင်းတစ်သက်လုံး ရုန်းကန်သမျှက ငါ့ရဲ့one-second ပျင်းရိမှုစာစ",
    "အခုမှဘာလို့စောက်အပိုးကျိုးပြနေတာလဲ",
    "ရာဇဝင်ထဲကဘောမကတော့ကွာ",
    "မင်းအမေစောက်ချိုးမျိုးမချိုးနိုင်လိုးမသား",
    "မပင်ပန်းဘူးလား ငါဆဲတာပဲခံနေ",
    "ငါအသိအမှတ်ပြုတာခံရဖို့မင်းစာအဲ့လောက်ကုန်းရေးပြနေတာလား",
]

# State variables
ATTACK_TASK = None
TROLL_TASK = None
REPLY_LOOP_TASK = None
REPLY_ACTIVE = False
GHOST_ENABLED = False
CALL_ACTIVE = False
ACTIVE_CALL = None

SET_TARGET = None
WATCHED_USERS = set()
WATCH_TASKS = {}
_msg_idx = 0

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)


def _is_allowed_sender(event):
  if not OWNER_IDS:
    return True
  return event.sender_id in OWNER_IDS


def _next_line():
  global _msg_idx
  if not TROLL_MESSAGES:
    return "Hello"
  line = TROLL_MESSAGES[_msg_idx % len(TROLL_MESSAGES)]
  _msg_idx += 1
  return line


def _format_mention(user):
  if not user:
    return ""
  name = (
      getattr(user, "first_name", None)
      or getattr(user, "username", None)
      or "user"
  )
  name = str(name).replace("[", "").replace("]", "").strip() or "user"
  return f"[{name}](tg://user?id={user.id})"


async def _resolve_target(event, raw_arg=""):
  target = (raw_arg or "").strip()
  if target:
    try:
      lookup = (
          int(target) if target.lstrip("-").isdigit() else target.lstrip("@")
      )
      entity = await client.get_entity(lookup)
      return entity, _format_mention(entity)
    except Exception:
      if target.startswith("@"):
        return None, target

  if event.is_reply:
    try:
      reply = await event.get_reply_message()
      if reply:
        sender = await reply.get_sender()
        if sender:
          return sender, _format_mention(sender)
        if reply.sender_id:
          return None, f"[user](tg://user?id={reply.sender_id})"
    except Exception:
      pass

  if SET_TARGET:
    try:
      if isinstance(SET_TARGET, int):
        entity = await client.get_entity(SET_TARGET)
        return entity, _format_mention(entity)
      return SET_TARGET, _format_mention(SET_TARGET)
    except Exception:
      pass

  return None, ""


async def _safe_send(chat_id, text, reply_to=None, parse_mode=None):
  while True:
    try:
      async with client.action(chat_id, "typing"):
        await asyncio.sleep(0.12)
        msg = await client.send_message(
            chat_id, text, reply_to=reply_to, parse_mode=parse_mode
        )
      return msg
    except FloodWaitError as e:
      wait_sec = int(getattr(e, "seconds", 5)) + 1
      await asyncio.sleep(wait_sec)
    except asyncio.CancelledError:
      raise
    except Exception:
      return None


async def _cancel_task(task):
  if task and not task.done():
    task.cancel()
    try:
      await task
    except asyncio.CancelledError:
      pass


async def _attack_loop(chat_id, mention_str, reply_to_id=None):
  try:
    while True:
      line = _next_line()
      text = f"{mention_str} {line}".strip() if mention_str else line
      pm = "md" if (mention_str and mention_str.startswith("[")) else None
      sent = await _safe_send(chat_id, text, reply_to=reply_to_id, parse_mode=pm)
      if not sent:
        break
      await asyncio.sleep(TROLL_DELAY)
  except asyncio.CancelledError:
    pass


async def _reply_spam_loop(chat_id, target_msg_id, mention_str=""):
  try:
    while REPLY_ACTIVE:
      line = _next_line()
      text = f"{mention_str} {line}".strip() if mention_str else line
      pm = "md" if (mention_str and mention_str.startswith("[")) else None
      sent = await _safe_send(
          chat_id, text, reply_to=target_msg_id, parse_mode=pm
      )
      if not sent:
        break
      await asyncio.sleep(TROLL_DELAY)
  except asyncio.CancelledError:
    pass


async def _watch_spam_loop(chat_id, user_id, mention_str, trigger_msg_id):
  try:
    for _ in range(5):
      line = _next_line()
      text = f"{mention_str} {line}".strip() if mention_str else line
      pm = "md" if (mention_str and mention_str.startswith("[")) else None
      await _safe_send(chat_id, text, reply_to=trigger_msg_id, parse_mode=pm)
      await asyncio.sleep(TROLL_DELAY)
  except asyncio.CancelledError:
    pass
  finally:
    WATCH_TASKS.pop((chat_id, user_id), None)


def _match_any(text, triggers):
  raw = (text or "").strip()
  if not raw:
    return False
  first_token = raw.split()[0].split("@")[0].lower()
  raw_lower = raw.lower()
  for trig in triggers:
    t = trig.strip().lower()
    if not t:
      continue
    if raw_lower == t or raw_lower.startswith(t + " ") or first_token == t:
      return True
  return False


def _extract_arg(text, triggers):
  raw = (text or "").strip()
  raw_lower = raw.lower()
  for trig in triggers:
    t = trig.strip().lower()
    if raw_lower == t:
      return ""
    if raw_lower.startswith(t + " "):
      return raw[len(trig) :].strip()
    parts = raw.split(maxsplit=1)
    if parts[0].split("@")[0].lower() == t:
      return parts[1].strip() if len(parts) > 1 else ""
  parts = raw.split(maxsplit=1)
  return parts[1].strip() if len(parts) > 1 else ""


# Trigger definitions
START_TRIGGERS = ["/start"]
GO_TRIGGERS = ["ဒီမအေလိုးကိုသတ်", "/go"]
ATTACK_TRIGGERS = ["လိုးသတ်လိုက်", "/attack"]
STOP_TRIGGERS = ["သနားသွားပြီ", "/stop", "တော်လောက်ပြီ"]
SENDALL_TRIGGERS = ["စာဖြန့်", "/sendall"]
REPLY_TRIGGERS = ["ငါမင်းကိုသတိထားမိသွားပြီ", "/reply"]
UNREPLY_TRIGGERS = ["ထင်သလောက်လဲအသုံးမကျဘူး", "/unreply"]
BAN_TRIGGERS = ["ကန်ထုတ်လိုက်", "/ban"]
UNBAN_TRIGGERS = ["ဖြည်လိုက်", "/unban"]
MUTE_TRIGGERS = ["နားငြီးတယ်", "/mute"]
UNMUTE_TRIGGERS = ["ဆက်ပြော", "/unmute"]
ADM_TRIGGERS = ["မင်းအတွက်adm", "/adm"]
DISADM_TRIGGERS = ["ဖြုတ်adm", "/disadm"]
PIN_TRIGGERS = ["တော်တယ်", "/pin"]
UNPIN_TRIGGERS = ["မတော်ဘူး", "/unpin"]
FIGHT_TRIGGERS = ["အကုန်လိုးမယ်ကွာ", "/fight"]
CALL_TRIGGERS = ["ထကြစမ်း", "/call"]
STOPCALL_TRIGGERS = ["ရပြီ", "/stopcall"]
ID_TRIGGERS = ["ထောက်ခံစာပြ", "/id"]
SCAN_TRIGGERS = ["တရားဝင်လား", "/scan"]
WATCH_TRIGGERS = ["သေချာကြိုဆိုလိုက်", "/watch"]
UNMATCH_TRIGGERS = ["ထားလိုက်တော့", "/unmatch", "/unwatch"]
NAME_TRIGGERS = ["နာမည်", "/name"]


# --- /start Permission Request ---
@client.on(
    events.NewMessage(func=lambda e: _match_any(e.raw_text, START_TRIGGERS))
)
async def cmd_start(event):
  if _is_allowed_sender(event):
    if event.out:
      await event.edit("Bot Ready! Command များ အသုံးပြုနိုင်ပါပြီ။")
    else:
      await event.reply("Bot Ready! Command များ အသုံးပြုနိုင်ပါပြီ။")
    return

  sender = await event.get_sender()
  uid = event.sender_id
  fname = getattr(sender, "first_name", "Unknown") if sender else "Unknown"
  uname = (
      f"@{sender.username}"
      if (sender and getattr(sender, "username", None))
      else "None"
  )

  req_text = (
      "🔔 **Bot Permissions တောင်းခံမှု**\n\n"
      f"• Name: {fname}\n"
      f"• Username: {uname}\n"
      f"• User ID: `{uid}`\n"
      f"• Chat ID: `{event.chat_id}`\n\n"
      "ခွင့်ပြုမည်ဆိုပါက `OWNER_IDS` ထဲ ထည့်ပေးပါ။"
  )

  for oid in OWNER_IDS:
    try:
      await client.send_message(oid, req_text, parse_mode="md")
    except Exception:
      pass

  await event.reply(
      "အရင်ဆုံး Owner ဆီမှာ Bot Permissions တောင်းခံပေးပြီးမှ ပြန်လာစမ်းပါ"
  )


# --- Attack & Stop ---
@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e)
            and (
                _match_any(e.raw_text, GO_TRIGGERS)
                or _match_any(e.raw_text, ATTACK_TRIGGERS)
            )
        ),
    )
)
async def cmd_go_attack(event):
  global ATTACK_TASK
  all_t = GO_TRIGGERS + ATTACK_TRIGGERS
  raw_arg = _extract_arg(event.raw_text, all_t)
  _, mention_str = await _resolve_target(event, raw_arg)
  reply_id = event.reply_to_msg_id if event.is_reply else None

  try:
    await event.delete()
  except Exception:
    pass

  await _cancel_task(ATTACK_TASK)
  ATTACK_TASK = asyncio.create_task(
      _attack_loop(event.chat_id, mention_str, reply_id)
  )


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, STOP_TRIGGERS)
        ),
    )
)
async def cmd_stop(event):
  global ATTACK_TASK, TROLL_TASK, REPLY_LOOP_TASK, REPLY_ACTIVE
  try:
    await event.delete()
  except Exception:
    pass

  REPLY_ACTIVE = False
  await _cancel_task(ATTACK_TASK)
  await _cancel_task(TROLL_TASK)
  await _cancel_task(REPLY_LOOP_TASK)
  ATTACK_TASK = None
  TROLL_TASK = None
  REPLY_LOOP_TASK = None


# --- Sendall / Broadcast ---
@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, SENDALL_TRIGGERS)
        ),
    )
)
async def cmd_sendall(event):
  announcement = _extract_arg(event.raw_text, SENDALL_TRIGGERS)
  if not announcement and event.is_reply:
    r = await event.get_reply_message()
    if r and r.raw_text:
      announcement = r.raw_text.strip()

  if not announcement:
    await event.edit(
        "သုံးနည်း: `စာဖြန့် စာသား` (သို့မဟုတ် `/sendall စာသား`)"
    )
    return

  await event.edit("Group တွေဆီ ပို့နေပါတယ်...")
  ok_cnt = 0
  fail_cnt = 0
  async for dialog in client.iter_dialogs():
    if dialog.is_group:
      sent = await _safe_send(dialog.id, announcement)
      if sent:
        ok_cnt += 1
      else:
        fail_cnt += 1
      await asyncio.sleep(BROADCAST_DELAY)

  await event.edit(
      f"ပြီးပါပြီ — Group {ok_cnt} ခု ရောက်၊ {fail_cnt} ခု မရောက်။"
  )


# --- Reply Loop ---
@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, REPLY_TRIGGERS)
        ),
    )
)
async def cmd_reply(event):
  global REPLY_ACTIVE, REPLY_LOOP_TASK
  if not event.is_reply:
    await event.edit("Reply ထောက်ကိုက်မယ့် စာကို reply ထောက်ပြီး ရိုက်ပါ။")
    return

  reply_msg = await event.get_reply_message()
  sender = await reply_msg.get_sender()
  mention_str = _format_mention(sender)

  try:
    await event.delete()
  except Exception:
    pass

  REPLY_ACTIVE = True
  await _cancel_task(REPLY_LOOP_TASK)
  REPLY_LOOP_TASK = asyncio.create_task(
      _reply_spam_loop(event.chat_id, reply_msg.id, mention_str)
  )


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, UNREPLY_TRIGGERS)
        ),
    )
)
async def cmd_unreply(event):
  global REPLY_ACTIVE, REPLY_LOOP_TASK
  REPLY_ACTIVE = False
  try:
    await event.delete()
  except Exception:
    pass
  await _cancel_task(REPLY_LOOP_TASK)
  REPLY_LOOP_TASK = None


# --- Moderation & Admin ---
async def _get_action_user(event, triggers):
  arg = _extract_arg(event.raw_text, triggers)
  if arg:
    lookup = int(arg) if arg.lstrip("-").isdigit() else arg.lstrip("@")
    return await client.get_entity(lookup)
  if event.is_reply:
    r = await event.get_reply_message()
    if r:
      return await r.get_sender()
  return None


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, BAN_TRIGGERS)
        ),
    )
)
async def cmd_ban(event):
  try:
    user = await _get_action_user(event, BAN_TRIGGERS)
    if not user:
      await event.edit("Reply ထောက် (သို့) ID/username ထည့်ပါ။")
      return
    rights = ChatBannedRights(until_date=None, view_messages=True)
    await client(EditBannedRequest(event.chat_id, user.id, rights))
    await event.edit("ကန်ထုတ်လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, UNBAN_TRIGGERS)
        ),
    )
)
async def cmd_unban(event):
  try:
    user = await _get_action_user(event, UNBAN_TRIGGERS)
    if not user:
      await event.edit("Reply ထောက် (သို့) ID/username ထည့်ပါ။")
      return
    rights = ChatBannedRights(until_date=None, view_messages=False)
    await client(EditBannedRequest(event.chat_id, user.id, rights))
    await event.edit("ဖြည်လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, MUTE_TRIGGERS)
        ),
    )
)
async def cmd_mute(event):
  try:
    user = await _get_action_user(event, MUTE_TRIGGERS)
    if not user:
      await event.edit("Reply ထောက် (သို့) ID/username ထည့်ပါ။")
      return
    rights = ChatBannedRights(until_date=None, send_messages=True)
    await client(EditBannedRequest(event.chat_id, user.id, rights))
    await event.edit("Mute လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, UNMUTE_TRIGGERS)
        ),
    )
)
async def cmd_unmute(event):
  try:
    user = await _get_action_user(event, UNMUTE_TRIGGERS)
    if not user:
      await event.edit("Reply ထောက် (သို့) ID/username ထည့်ပါ။")
      return
    rights = ChatBannedRights(until_date=None, send_messages=False)
    await client(EditBannedRequest(event.chat_id, user.id, rights))
    await event.edit("Unmute လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, ADM_TRIGGERS)
        ),
    )
)
async def cmd_adm(event):
  try:
    user = await _get_action_user(event, ADM_TRIGGERS)
    if not user:
      await event.edit("Reply ထောက် (သို့) ID/username ထည့်ပါ။")
      return
    title = _extract_arg(event.raw_text, ADM_TRIGGERS) or "Admin"
    rights = ChatAdminRights(
        change_info=True,
        delete_messages=True,
        ban_users=True,
        invite_users=True,
        pin_messages=True,
        manage_call=True,
    )
    await client(EditAdminRequest(event.chat_id, user.id, rights, title))
    await event.edit("Admin ခန့်လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, DISADM_TRIGGERS)
        ),
    )
)
async def cmd_disadm(event):
  try:
    user = await _get_action_user(event, DISADM_TRIGGERS)
    if not user:
      await event.edit("Reply ထောက် (သို့) ID/username ထည့်ပါ။")
      return
    rights = ChatAdminRights()
    await client(EditAdminRequest(event.chat_id, user.id, rights, ""))
    await event.edit("Admin ဖြုတ်လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


# --- Pin / Unpin / Fight ---
@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, PIN_TRIGGERS)
        ),
    )
)
async def cmd_pin(event):
  if not event.is_reply:
    await event.edit("Pin လုပ်မယ့် စာကို reply ထောက်ပါ။")
    return
  try:
    silent = "silent" in _extract_arg(event.raw_text, PIN_TRIGGERS).lower()
    await client(
        UpdatePinnedMessageRequest(
            event.chat_id, event.reply_to_msg_id, silent=silent
        )
    )
    await event.edit("Pin လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, UNPIN_TRIGGERS)
        ),
    )
)
async def cmd_unpin(event):
  try:
    msg_id = event.reply_to_msg_id if event.is_reply else None
    await client(
        UpdatePinnedMessageRequest(event.chat_id, msg_id, unpin=True)
    )
    await event.edit("Unpin လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, FIGHT_TRIGGERS)
        ),
    )
)
async def cmd_fight(event):
  global ATTACK_TASK
  raw_arg = _extract_arg(event.raw_text, FIGHT_TRIGGERS)
  _, mention_str = await _resolve_target(event, raw_arg)
  reply_id = event.reply_to_msg_id if event.is_reply else None
  try:
    await event.delete()
  except Exception:
    pass
  await _cancel_task(ATTACK_TASK)
  ATTACK_TASK = asyncio.create_task(
      _attack_loop(event.chat_id, mention_str, reply_id)
  )


# --- Call / Stopcall ---
@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, CALL_TRIGGERS)
        ),
    )
)
async def cmd_call(event):
  global CALL_ACTIVE, ACTIVE_CALL
  try:
    res = await client(CreateGroupCallRequest(peer=event.chat_id))
    ACTIVE_CALL = res
    CALL_ACTIVE = True
    await event.edit("Call စတင်လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Call error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, STOPCALL_TRIGGERS)
        ),
    )
)
async def cmd_stopcall(event):
  global CALL_ACTIVE, ACTIVE_CALL
  try:
    if ACTIVE_CALL and getattr(ACTIVE_CALL, "updates", None):
      for upd in ACTIVE_CALL.updates:
        call_obj = getattr(upd, "call", None)
        if call_obj:
          await client(LeaveGroupCallRequest(call=call_obj, source=0))
    CALL_ACTIVE = False
    ACTIVE_CALL = None
    await event.edit("Call ရပ်လိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Stopcall error: {e}")


# --- ID / Scan / Watch / Unmatch ---
@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, ID_TRIGGERS)
        ),
    )
)
async def cmd_id(event):
  if event.is_reply:
    r = await event.get_reply_message()
    u = await r.get_sender()
    uid = getattr(u, "id", r.sender_id)
    uname = getattr(u, "first_name", "User")
    await event.edit(f"Name: {uname}\nUser ID: `{uid}`\nChat ID: `{event.chat_id}`")
  else:
    me = await client.get_me()
    await event.edit(f"My ID: `{me.id}`\nChat ID: `{event.chat_id}`")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, SCAN_TRIGGERS)
        ),
    )
)
async def cmd_scan(event):
  try:
    if event.is_reply:
      r = await event.get_reply_message()
      u = await r.get_sender()
      await event.edit(
          f"Scan Info\nName: {getattr(u, 'first_name', '')}\n"
          f"Username: @{getattr(u, 'username', 'None')}\n"
          f"ID: `{getattr(u, 'id', r.sender_id)}`"
      )
    else:
      chat = await event.get_chat()
      await event.edit(
          f"Chat Scan\nTitle: {getattr(chat, 'title', 'PM')}\n"
          f"Chat ID: `{event.chat_id}`"
      )
  except Exception as e:
    await event.edit(f"Scan error: {e}")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, WATCH_TRIGGERS)
        ),
    )
)
async def cmd_watch(event):
  raw_arg = _extract_arg(event.raw_text, WATCH_TRIGGERS)
  user, _ = await _resolve_target(event, raw_arg)
  if not user:
    await event.edit("Watch လုပ်မယ့်သူကို reply ထောက် (သို့) ID/username ထည့်ပါ။")
    return
  WATCHED_USERS.add(user.id)
  await event.edit(f"Watching `{user.id}` ({getattr(user, 'first_name', '')})")


@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, UNMATCH_TRIGGERS)
        ),
    )
)
async def cmd_unmatch(event):
  raw_arg = _extract_arg(event.raw_text, UNMATCH_TRIGGERS)
  user, _ = await _resolve_target(event, raw_arg)
  if user and user.id in WATCHED_USERS:
    WATCHED_USERS.remove(user.id)
    await event.edit(f"Unmatched `{user.id}`")
  else:
    WATCHED_USERS.clear()
    await event.edit("Watch list ရှင်းလိုက်ပြီ။")


@client.on(events.NewMessage(incoming=True))
async def _watch_listener(event):
  if not WATCHED_USERS:
    return
  if event.sender_id not in WATCHED_USERS:
    return
  key = (event.chat_id, event.sender_id)
  if key in WATCH_TASKS and not WATCH_TASKS[key].done():
    return
  sender = await event.get_sender()
  mention = _format_mention(sender)
  WATCH_TASKS[key] = asyncio.create_task(
      _watch_spam_loop(event.chat_id, event.sender_id, mention, event.id)
  )


# --- Name ---
@client.on(
    events.NewMessage(
        outgoing=True,
        func=lambda e: (
            _is_allowed_sender(e) and _match_any(e.raw_text, NAME_TRIGGERS)
        ),
    )
)
async def cmd_name(event):
  new_name = _extract_arg(event.raw_text, NAME_TRIGGERS)
  if not new_name:
    await event.edit("သုံးနည်း: `နာမည် နာမည်သစ်` (သို့မဟုတ် `/name နာမည်သစ်`)")
    return
  try:
    await client(UpdateProfileRequest(first_name=new_name))
    await event.edit(f"နာမည်ကို `{new_name}` ပြောင်းလိုက်ပြီ။")
  except Exception as e:
    await event.edit(f"Error: {e}")


# --- Health Web Server for Render ---
async def health_handler(request):
  return web.Response(text="OK", status=200)


async def start_web_server():
  app = web.Application()
  app.router.add_get("/", health_handler)
  app.router.add_get("/health", health_handler)
  runner = web.AppRunner(app)
  await runner.setup()
  site = web.TCPSite(runner, "0.0.0.0", PORT)
  await site.start()


async def main():
  await start_web_server()
  await client.start()
  print("Userbot started!")
  await client.run_until_disconnected()


if __name__ == "__main__":
  asyncio.run(main())
