import json, os, subprocess, sys, urllib.parse, urllib.request

token = os.environ["TELEGRAM_TOKEN"].strip()
api = f"https://api.telegram.org/bot{token}/"

def call(method, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    with urllib.request.urlopen(api + method, body, timeout=30) as r:
        return json.loads(r.read())["result"]

report = subprocess.run([sys.executable, "daily_check.py"],
                        capture_output=True, text=True, check=True).stdout
print(report)

chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
if not chat:
    ids = [u["message"]["chat"]["id"] for u in call("getUpdates")
           if u.get("message", {}).get("chat", {}).get("type") == "private"]
    if not ids:
        sys.exit("Send 'hi' to your bot, then run again.")
    chat = ids[-1]
    print("YOUR CHAT ID:", chat)

call("sendMessage", {"chat_id": chat, "text": report})
if "Could not get" in report:
    sys.exit(1)
