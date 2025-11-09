import requests, random, string, uuid
from datetime import datetime
from asmix import Instagram
import telebot

# ------------------------------
#  Telegram Bot Settings
# ------------------------------
BOT_TOKEN = "you"
print(' send start to bot')
bot = telebot.TeleBot(BOT_TOKEN)

# ------------------------------
#  Helper Functions (same logic as your script)
# ------------------------------
def generate_device_info():
    ANDROID_ID = f"android-{''.join(random.choices(string.hexdigits.lower(), k=16))}"
    USER_AGENT = f"Instagram 394.0.0.46.81 Android ({random.choice(['28/9','29/10','30/11','31/12'])}; {random.choice(['240dpi','320dpi','480dpi'])}; {random.choice(['720x1280','1080x1920','1440x2560'])}; {random.choice(['samsung','xiaomi','huawei','oneplus','google'])}; {random.choice(['SM-G975F','Mi-9T','P30-Pro','ONEPLUS-A6003','Pixel-4'])}; intel; en_US; {random.randint(100000000,999999999)})"
    WATERFALL_ID = str(uuid.uuid4())
    timestamp = int(datetime.now().timestamp())
    nums = ''.join([str(random.randint(1, 100)) for _ in range(4)])
    PASSWORD = f'#PWD_INSTAGRAM:0:{timestamp}:ethan@{nums}'
    return ANDROID_ID, USER_AGENT, WATERFALL_ID, PASSWORD

def make_headers(mid="", user_agent=""):
    return {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Bloks-Version-Id": "e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd",
        "X-Mid": mid,
        "User-Agent": user_agent,
        "Content-Length": "9481"
    }

def reset_instagram_password(user, reset_link):
    try:
        ANDROID_ID, USER_AGENT, WATERFALL_ID, PASSWORD = generate_device_info()
        # parse uidb36 and token
        uidb36 = reset_link.split("uidb36=")[1].split("&token=")[0]
        token = reset_link.split("&token=")[1].split(":")[0]

        url = "https://i.instagram.com/api/v1/accounts/password_reset/"
        data = {
            "source": "one_click_login_email",
            "uidb36": uidb36,
            "device_id": ANDROID_ID,
            "token": token,
            "waterfall_id": WATERFALL_ID
        }
        r = requests.post(url, headers=make_headers(user_agent=USER_AGENT), data=data)
        if "user_id" not in r.text:
            return {"success": False, "error": f"Error in reset request: {r.text}"}

        mid = r.headers.get("Ig-Set-X-Mid")
        resp_json = r.json()
        user_id = resp_json.get("user_id")
        cni = resp_json.get("cni")
        nonce_code = resp_json.get("nonce_code")
        challenge_context = resp_json.get("challenge_context")

        url2 = "https://i.instagram.com/api/v1/bloks/apps/com.instagram.challenge.navigation.take_challenge/"
        data2 = {
            "user_id": str(user_id),
            "cni": str(cni),
            "nonce_code": str(nonce_code),
            "bk_client_context": '{"bloks_version":"e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd","styles_id":"instagram"}',
            "challenge_context": str(challenge_context),
            "bloks_versioning_id": "e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd",
            "get_challenge": "true"
        }
        r2 = requests.post(url2, headers=make_headers(mid, USER_AGENT), data=data2).text
        if str(cni) not in r2:
            return {"success": False, "error": f"Challenge info error: {r2}"}

        challenge_context_final = r2.replace('\\', '').split(f'(bk.action.i64.Const, {cni}), "')[1].split('", (bk.action.bool.Const, false)))')[0]

        data3 = {
            "is_caa": "False",
            "source": "",
            "uidb36": "",
            "error_state": {"type_name":"str","index":0,"state_id":1048583541},
            "afv": "",
            "cni": str(cni),
            "token": "",
            "has_follow_up_screens": "0",
            "bk_client_context": {"bloks_version":"e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd","styles_id":"instagram"},
            "challenge_context": challenge_context_final,
            "bloks_versioning_id": "e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd",
            "enc_new_password1": PASSWORD,
            "enc_new_password2": PASSWORD
        }
        requests.post(url2, headers=make_headers(mid, USER_AGENT), data=data3)

        new_password = PASSWORD.split(":")[-1]
        return {"success": True, "username": user, "password": new_password}

    except Exception as e:
        return {"success": False, "error": str(e)}

# ------------------------------
#  Bot Flow: request username -> verify -> request link -> reset
# ------------------------------
user_state = {}  # chat_id -> {"state": "await_username"|"await_link", "username": "..."} 

@bot.message_handler(commands=["start"])
def cmd_start(message):
    chat_id = message.chat.id
    user_state.pop(chat_id, None)
    user_state[chat_id] = {"state": "await_username"}
    bot.send_message(chat_id, "Please send the Instagram username to check:")

@bot.message_handler(func=lambda m: True)
def handle_all(message):
    chat_id = message.chat.id
    text = message.text.strip()

    # if no state, start fresh
    if chat_id not in user_state:
        user_state[chat_id] = {"state": "await_username"}
        bot.send_message(chat_id, "Please send the Instagram username to check:")
        return

    state = user_state[chat_id].get("state")

    # waiting for username
    if state == "await_username":
        username = text
        bot.send_message(chat_id, "Checking username, please wait...")
        try:
            info = Instagram.info(username)
        except Exception as e:
            user_state.pop(chat_id, None)
            bot.send_message(chat_id, f"Failed to check username: {str(e)}")
            return

        if info is None:
            user_state.pop(chat_id, None)
            bot.send_message(chat_id, "Account not found or banned. Operation cancelled.")
            return
        else:
            # success -> store username and ask for reset link
            user_state[chat_id] = {"state": "await_link", "username": username}
            bot.send_message(chat_id, "Username verified. Now send the Instagram password reset link:")
            return

    # waiting for reset link
    if state == "await_link":
        reset_link = text
        username = user_state[chat_id].get("username")
        bot.send_message(chat_id, "Processing the reset link...")
        result = reset_instagram_password(username, reset_link)

        if result.get("success"):
            bot.send_message(chat_id, "Password reset successful.")
            bot.send_message(chat_id, f"Username: {result['username']}\nNew password: {result['password']}\nBy: @FFNZZ")
        else:
            bot.send_message(chat_id, f"Failed: {result.get('error')}")
        user_state.pop(chat_id, None)
        return

# start polling
if __name__ == "__main__":
    bot.polling(non_stop=True)