import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, ChatPermissions
from datetime import datetime, timedelta
import pytz
import threading
import time
import html
# --- CONFIG ---
BOT_TOKEN = "8493860024:AAEYMSPEkA1dPWI4N2YWWH3q_kGEUMnxiI8"
REQUIRED_CHANNEL = "@panther_x_store"  # your channel username
bot = telebot.TeleBot(BOT_TOKEN)
# Store verified users to avoid repeat
verified_users = set()
# --- Check if user joined the channel ---
def check_user_membership(user_id):
    try:
        member = bot.get_chat_member(REQUIRED_CHANNEL, user_id)
        return member.status not in ['left', 'kicked']
    except:
        return False
# --- Auto-delete message after delay ---
def delete_after_delay(chat_id, message_id, delay=60):
    time.sleep(delay)
    try:
        bot.delete_message(chat_id, message_id)
    except:
        pass
# --- Restrict (mute) user for 1 min ---
def mute_user(chat_id, user_id, until_time):
    try:
        bot.restrict_chat_member(
            chat_id,
            user_id,
            until_date=until_time,
            permissions=ChatPermissions(
                can_send_messages=False,
                can_send_media_messages=False,
                can_send_polls=False,
                can_send_other_messages=False,
                can_add_web_page_previews=False,
                can_change_info=False,
                can_invite_users=False,
                can_pin_messages=False
            )
        )
    except Exception as e:
        print(f"Error muting user {user_id}: {e}")
# --- Unmute user ---
def unmute_user(chat_id, user_id):
    try:
        bot.restrict_chat_member(
            chat_id,
            user_id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=True,
                can_send_polls=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_change_info=False,
                can_invite_users=True,
                can_pin_messages=False
            )
        )
    except Exception as e:
        print(f"Error unmuting user {user_id}: {e}")
# --- Format user mention with name ---
def format_user_mention(user):
    name = html.escape(user.first_name or "")
    if user.last_name:
        name += f" {html.escape(user.last_name)}"

    if user.username:
        return f'<a href="tg://user?id={user.id}">{name}</a>'
    else:
        return name
# --- Handle all messages ---
@bot.message_handler(func=lambda message: True)
def handle_messages(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    user_mention = format_user_mention(message.from_user)
    # If already verified, allow normal chat
    if user_id in verified_users:
        return
    # Check membership
    if not check_user_membership(user_id):
        # India timezone
        india = pytz.timezone("Asia/Kolkata")
        mute_until = datetime.now(india) + timedelta(minutes=1)
        mute_until_str = mute_until.strftime("%d/%m/%Y %H:%M:%S")
        # Mute user for 1 min
        mute_user(chat_id, user_id, mute_until)
        # Create inline buttons
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton("📢 Subscribe Our Channel", url=f"[https://t.me/](https://t.me/){REQUIRED_CHANNEL.replace('@','')}"),
        )
        markup.add(
            InlineKeyboardButton("✅ OK I SUBSCRIBED", callback_data=f"verify_{user_id}")
        )
        # Send subscribe message
        text = (
            f"{user_mention} [{user_id}] to be accepted in the group, please subscribe to "
            f"<a href='[https://t.me/](https://t.me/){REQUIRED_CHANNEL.replace('@','')}'>Our channel</a>. "
            f"Once joined, click the button below.\n\n"
            f"Action: Muted 🔇 until {mute_until_str}."
        )
        sent = bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
        # Delete after 1 min
        threading.Thread(target=delete_after_delay, args=(chat_id, sent.message_id, 60)).start()
        # Delete user's original message
        try:
            bot.delete_message(chat_id, message.message_id)
        except:
            pass
    else:
        # If joined but not in verified set → mark verified
        if user_id not in verified_users:
            verified_users.add(user_id)
            unmute_user(chat_id, user_id)
            text = f"{user_mention} verified and unmuted. Welcome!"
            sent = bot.send_message(chat_id, text, parse_mode='HTML')
            threading.Thread(target=delete_after_delay, args=(chat_id, sent.message_id, 60)).start()
# --- Handle button clicks (I SUBSCRIBED) ---
@bot.callback_query_handler(func=lambda call: call.data.startswith("verify_"))
def callback_verify(call: CallbackQuery):
    user_id = int(call.data.split("_")[1])
    chat_id = call.message.chat.id
    user_mention = format_user_mention(call.from_user)
    if check_user_membership(user_id):
        if user_id not in verified_users:
            verified_users.add(user_id)
            unmute_user(chat_id, user_id)
            # Delete old subscribe message
            try:
                bot.delete_message(chat_id, call.message.message_id)
            except:
                pass
            # Send verified message
            text = f"{user_mention} verified and unmuted. Welcome!"
            sent = bot.send_message(chat_id, text, parse_mode='HTML')
            threading.Thread(target=delete_after_delay, args=(chat_id, sent.message_id, 60)).start()
    else:
        bot.answer_callback_query(call.id, "❌ You haven't subscribed yet!")
# --- Start bot ---
if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling()