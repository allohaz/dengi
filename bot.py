import json, os, random, sys, time, urllib.request, uuid

# ===== НАСТРОЙКИ =====
PRICE = 50                       # цена в звёздах Telegram
FILE = "TGP_otvety_1-20.docx"     # какой файл продаём
TITLE = "📚 Ответы по ТГП"
ABOUT = "Ответы к экзамену по теории государства и права"
SUPPORT = "🆘 Что-то сломалось? Пиши @allohaz"

JOKES = [
    "🎓 Студент знает всё за ночь до экзамена. Главное, чтобы ночь была длинной.",
    "📚 Я выучил первый вопрос! Осталось всего... лучше не считать.",
    "☕ Кофе выпит, кот поглажен, конспект не открыт. Всё по плану.",
    "⚖️ Теория насилия: это когда 20 вопросов за одну ночь.",
    "🍀 Халява, приди! А пока она в пути, вот тебе ответы.",
    "👑 На экзамене ты монарх: царствуешь, но не правишь. Правит билет.",
]
# =====================

os.chdir(os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__)))

def load(name, default):
    try:
        with open(name, encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return default

def save(name, text):
    with open(name, "w", encoding="utf-8") as f:
        f.write(text)

TOKEN = load("token.txt", "")
if not TOKEN:
    TOKEN = input("Вставь токен от @BotFather и нажми Enter: ").strip()
    save("token.txt", TOKEN)

paid = json.loads(load("paid.json", "{}"))   # кто уже купил

def api(method, data=None, body=None, ctype="application/json"):
    if body is None:
        body = json.dumps(data or {}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        body, {"Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["result"]

def say(chat, text):
    api("sendMessage", {"chat_id": chat, "text": text})

def send_file(chat):
    b = uuid.uuid4().hex
    with open(FILE, "rb") as f:
        content = f.read()
    head = (f'--{b}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat}\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="document"; filename="{FILE}"\r\n'
            f'Content-Type: application/octet-stream\r\n\r\n').encode()
    api("sendDocument", body=head + content + f"\r\n--{b}--\r\n".encode(),
        ctype=f"multipart/form-data; boundary={b}")

def handle(u):
    if "pre_checkout_query" in u:          # Telegram спрашивает: принять оплату?
        q = u["pre_checkout_query"]
        ok = q["currency"] == "XTR" and q["total_amount"] == PRICE
        data = {"pre_checkout_query_id": q["id"], "ok": ok}
        if not ok:
            data["error_message"] = "Цена изменилась, нажми /start ещё раз"
        api("answerPreCheckoutQuery", data)
        return
    m = u.get("message")
    if not m or m["chat"]["type"] != "private":
        return
    chat = m["chat"]["id"]
    if "successful_payment" in m:          # оплата прошла
        paid[str(chat)] = m["successful_payment"]["telegram_payment_charge_id"]
        save("paid.json", json.dumps(paid))
        say(chat, "🎉 Ура, оплата прошла! Лови спасательный круг:")
        send_file(chat)
        say(chat, "🍀 Ни пуха ни пера! Хочешь поднять настроение? Жми /joke")
    elif m.get("text", "").startswith("/paysupport"):
        say(chat, SUPPORT)
    elif m.get("text", "").startswith("/joke"):
        say(chat, random.choice(JOKES))
    elif str(chat) in paid:                # уже покупал: отдаём бесплатно
        say(chat, "😎 О, постоянный клиент! Держи ещё раз, бесплатно:")
        send_file(chat)
    else:
        say(chat, "👋 Привет, будущий юрист! Экзамен близко, а нервы не бесконечные 😅\n"
                  "Ниже ответы по ТГП. Шутка бесплатно: /joke")
        api("sendInvoice", {
            "chat_id": chat, "title": TITLE, "description": ABOUT,
            "payload": "file", "currency": "XTR",
            "prices": [{"label": TITLE, "amount": PRICE}]})

def main():
    if not os.path.exists(FILE):
        raise SystemExit(f"Нет файла {FILE} рядом с bot.py")
    print("Бот работает. Не закрывай это окно.")
    offset = 0
    while True:
        try:
            for u in api("getUpdates", {"offset": offset, "timeout": 30}):
                try:
                    handle(u)
                except Exception as e:
                    print("Ошибка:", e)
                offset = u["update_id"] + 1
        except Exception as e:
            print("Нет связи или неверный токен:", e)
            time.sleep(5)

if __name__ == "__main__":
    main()
