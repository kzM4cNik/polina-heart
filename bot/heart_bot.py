"""Команда «.я тебя люблю» в личном чате превращается в «кое-что важное 🤍» с кнопкой «открыть».

Бот подключается к аккаунту: Telegram → Настройки → Автоматизация чатов. Пароль и вход в аккаунт не нужны.
Токен хранится только в bot/token.txt и в git не попадает.
"""
import json, pathlib, sys, time, urllib.error, urllib.request

PAGE = "https://kzm4cnik.github.io/polina-heart/"
COMMAND = ".я тебя люблю"
TEXT = "<i>кое-что важное 🤍</i>"
BUTTON = "открыть"

HERE = pathlib.Path(__file__).parent
TOKEN_FILE, OWNER_FILE = HERE / "token.txt", HERE / "owner.txt"


def api(token, method, _timeout=30, **params):
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", json.dumps(params).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=_timeout) as r:
            return json.load(r)["result"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method}: {json.load(e).get('description', e.code)}") from None


def is_command(text):
    return " ".join((text or "").lower().split()).rstrip("!.)❤️🤍 ") == COMMAND


def owner_id():
    return int(OWNER_FILE.read_text()) if OWNER_FILE.exists() else None


def remember_owner(user):
    """Хозяин — первый, кто подключил бота; остальных бот не слушает."""
    if owner_id() is None:
        OWNER_FILE.write_text(str(user["id"]))
        print("Бот подключён к аккаунту:", user.get("first_name", ""))


def handle(token, upd, url):
    if conn := upd.get("business_connection"):
        if conn["is_enabled"]:
            remember_owner(conn["user"])
            if owner_id() == conn["user"]["id"] and not (conn.get("rights") or {}).get("can_reply"):
                print("ВНИМАНИЕ: включи боту право отвечать на сообщения, иначе он не сможет менять текст.")
        return
    msg = upd.get("business_message")
    if not msg or not is_command(msg.get("text")):
        return
    if owner_id() is None:
        remember_owner(api(token, "getBusinessConnection", business_connection_id=msg["business_connection_id"])["user"])
    if msg.get("from", {}).get("id") != owner_id():
        return
    time.sleep(0.4)
    api(token, "editMessageText", business_connection_id=msg["business_connection_id"], chat_id=msg["chat"]["id"],
        message_id=msg["message_id"], text=TEXT, parse_mode="HTML",
        reply_markup={"inline_keyboard": [[{"text": BUTTON, "url": url}]]})
    print("Готово, сообщение изменилось 🤍")


def main():
    if not TOKEN_FILE.exists():
        TOKEN_FILE.write_text(input("Вставь токен от @BotFather и нажми Enter: ").strip())
    token = TOKEN_FILE.read_text().strip()
    try:
        me = api(token, "getMe")
    except (RuntimeError, ValueError) as e:
        TOKEN_FILE.unlink()
        sys.exit(f"Токен не подошёл ({e}). Запусти ещё раз и вставь правильный.")
    if not me.get("can_connect_to_business"):
        print("ВНИМАНИЕ: в @BotFather у бота не включён Secretary Mode (раньше Business Mode).")
    # С Mini App страница откроется внутри Telegram, как в видео; без него — обычной ссылкой
    mini = me.get("has_main_web_app")
    url = f"https://t.me/{me['username']}?startapp" if mini else PAGE
    if not mini:
        print("Mini App в @BotFather не настроен: кнопка откроет страницу как обычную ссылку.")
    print(f"@{me['username']} работает. Напиши жене: {COMMAND}\nЧтобы выключить, закрой это окно.")
    offset = 0
    while True:
        try:
            for upd in api(token, "getUpdates", _timeout=60, offset=offset, timeout=50,
                           allowed_updates=["business_connection", "business_message"]):
                offset = upd["update_id"] + 1
                try:
                    handle(token, upd, url)
                except RuntimeError as e:
                    print("Не получилось:", e)
        except (OSError, RuntimeError) as e:
            print("Связь пропала, пробую ещё раз:", e)
            time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
