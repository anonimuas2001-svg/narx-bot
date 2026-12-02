import telebot
import requests
import re
import os
import threading
import time
from flask import Flask

# Hisobchi | @Narx_calc_bot
TOKEN = os.getenv("9200511422:AAET38_3U7HCyOe8qIR13FCL6brFsMY4snY") or "BU YERGA YANGI TOKENNI QO'Y"
bot = telebot.TeleBot(TOKEN)

app = Flask(__name__)
@app.route('/')
def home():
    return "Hisobchi ishlayapti!"
threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 10000))), daemon=True).start()

RATES = {"USD": 12021, "EUR": 14000, "GBP": 16000, "USDT": 12021, "UZS": 1, "TON": 35000, "BTC": 1000000000, "NOT": 20, "HMSTR": 5, "GRAM": 30000}
LAST_UPDATE = 0

def update():
    global LAST_UPDATE
    try:
        j = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10).json()
        usd_uzs = float(j["rates"]["UZS"])
        RATES["USD"] = usd_uzs
        RATES["USDT"] = usd_uzs
        RATES["EUR"] = usd_uzs / float(j["rates"]["EUR"])
        RATES["GBP"] = usd_uzs / float(j["rates"]["GBP"])
        RATES["UZS"] = 1
        try:
            c = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=the-open-network,bitcoin,notcoin,hamster-kombat,gram&vs_currencies=usd", timeout=10).json()
            if "the-open-network" in c:
                RATES["TON"] = float(c["the-open-network"]["usd"]) * usd_uzs
            if "bitcoin" in c:
                RATES["BTC"] = float(c["bitcoin"]["usd"]) * usd_uzs
            if "notcoin" in c:
                RATES["NOT"] = float(c["notcoin"]["usd"]) * usd_uzs
            if "hamster-kombat" in c:
                RATES["HMSTR"] = float(c["hamster-kombat"]["usd"]) * usd_uzs
            if "gram" in c:
                RATES["GRAM"] = float(c["gram"]["usd"]) * usd_uzs
        except:
            pass
        LAST_UPDATE = time.time()
    except:
        pass

def auto_update():
    while True:
        time.sleep(60)
        update()

update()
threading.Thread(target=auto_update, daemon=True).start()

EMOJI = {"USD":"💵","EUR":"💶","GBP":"💷","USDT":"💲","TON":"💎","BTC":"🟠","NOT":"⚫","HMSTR":"🐹","GRAM":"💎","UZS":"🇺🇿"}
FOOTER = "\n\nHisobchi : @Narx_calc_bot"

@bot.message_handler(func=lambda m: True)
def all_msg(m):
    try:
        t = (m.text or "").strip()
        if not t:
            return
        low = t.lower().replace(",", ".")
        if time.time() - LAST_UPDATE > 60:
            update()

        if re.fullmatch(r"[0-9\s\.\+\-\*\/x×÷\(\)]+", low) and any(c in low for c in ["+", "-", "*", "/", "x", "×", "÷"]):
            try:
                expr = low.replace("x", "*").replace("×", "*").replace("÷", "/")
                res = eval(expr, {"__builtins__": {}})
                if isinstance(res, float) and res.is_integer():
                    res = int(res)
                bot.reply_to(m, f"{t} = {res}{FOOTER}")
                return
            except:
                pass

        mm = re.search(r"(\d+(?:\.\d+)?)?\s*(usd|eur|gbp|usdt|ton|btc|not|hmstr|gram|uzs)\s*(?:to|ga|da|->|/)?\s*(usd|eur|gbp|usdt|ton|btc|not|hmstr|gram|uzs)?", low)
        if mm:
            amount = float(mm.group(1)) if mm.group(1) else 1
            cur = mm.group(2).upper()
            target = mm.group(3).upper() if mm.group(3) else "UZS"
            if cur in RATES and target in RATES and RATES[cur] > 0 and RATES[target] > 0:
                total = amount * RATES[cur] / RATES[target]
                e = EMOJI.get(cur, "")
                if target == "UZS":
                    if amount == 1:
                        bot.reply_to(m, f"{e} 1 {cur} = {total:,.0f} so'm{FOOTER}")
                    else:
                        bot.reply_to(m, f"{e} {amount:g} {cur} = {total:,.0f} so'm{FOOTER}")
                else:
                    te = EMOJI.get(target, "")
                    bot.reply_to(m, f"{e} {amount:g} {cur} = {total:,.2f} {te} {target}{FOOTER}")
                return

        if low in ["/start", "start", "salom", "hi"]:
            bot.reply_to(m, "Salom! Yoz: USD, 82 GBP, 100 USD to EUR\nHisob: 5+5, 2*2" + FOOTER)
            return
    except:
        pass

while True:
    try:
        bot.infinity_polling(skip_pending=True)
    except:
        time.sleep(5)
