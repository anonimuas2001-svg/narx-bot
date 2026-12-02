import telebot
import requests
import re
import os
import threading
import time
from flask import Flask
from telebot import types

TOKEN = "9200511422:AAET38_3U7HCyOe8qIR13FCL6brFsMY4snY"
bot = telebot.TeleBot(TOKEN)

app = Flask(__name__)
@app.route('/')
def home():
    return "Hisobchi ishlayapti!"
threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 10000))), daemon=True).start()

RATES = {"USD": 12042, "EUR": 14000, "GBP": 16000, "USDT": 12042, "UZS": 1, "TON": 11681, "BTC": 1000000000, "NOT": 20, "HMSTR": 5, "GRAM": 11718}
LAST = 0

def update():
    global LAST
    try:
        # Pul - open.er-api.com
        j = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10).json()
        u = float(j["rates"]["UZS"])
        RATES["USD"] = u
        RATES["USDT"] = u
        RATES["EUR"] = u / float(j["rates"]["EUR"])
        RATES["GBP"] = u / float(j["rates"]["GBP"])
        RATES["UZS"] = 1
        # Kripto - Binance dan, TON va GRAM ni alohida olamiz
        try:
            b = requests.get('https://api.binance.com/api/v3/ticker/price?symbols=["TONUSDT","GRAMUSDT","BTCUSDT","NOTUSDT","HMSTRUSDT"]', timeout=10).json()
            for x in b:
                p = float(x["price"]) * u
                if x["symbol"] == "TONUSDT": RATES["TON"] = p
                if x["symbol"] == "GRAMUSDT": RATES["GRAM"] = p
                if x["symbol"] == "BTCUSDT": RATES["BTC"] = p
                if x["symbol"] == "NOTUSDT": RATES["NOT"] = p
                if x["symbol"] == "HMSTRUSDT": RATES["HMSTR"] = p
        except:
            pass
        LAST = time.time()
    except:
        pass

def auto():
    while True:
        time.sleep(60)
        update()

update()
threading.Thread(target=auto, daemon=True).start()

EMOJI = {"USD":"💵","EUR":"💶","GBP":"💷","USDT":"💲","TON":"💎","BTC":"🟠","NOT":"⚫","HMSTR":"🐹","GRAM":"💎","UZS":"🇺🇿"}
FOOTER = "\n\nHisobchi : @Narx_calc_bot"
REMOVE = types.ReplyKeyboardRemove()

@bot.message_handler(func=lambda m: True)
def all_msg(m):
    try:
        t = (m.text or "").strip()
        if not t: return
        low = t.lower().replace(",", ".")
        if time.time() - LAST > 60:
            update()

        # Hisob: + - * /
        if re.fullmatch(r"[0-9\s\.\+\-\*\/x×÷\(\)]+", low) and any(c in low for c in ["+", "-", "*", "/", "x", "×", "÷"]):
            try:
                expr = low.replace("x", "*").replace("×", "*").replace("÷", "/")
                res = eval(expr, {"__builtins__": {}})
                if isinstance(res, float) and res.is_integer(): res = int(res)
                bot.reply_to(m, f"{t} = {res}{FOOTER}", reply_markup=REMOVE)
                return
            except:
                pass

        # Pul: USD, 82 GBP, 100 USD to EUR, TON, GRAM
        mm = re.search(r"(\d+(?:\.\d+)?)?\s*(usd|eur|gbp|usdt|ton|btc|not|hmstr|gram|uzs)\s*(?:to|ga|da|->|/)?\s*(usd|eur|gbp|usdt|ton|btc|not|hmstr|gram|uzs)?", low)
        if mm:
            amount = float(mm.group(1)) if mm.group(1) else 1
            cur = mm.group(2).upper()
            target = mm.group(3).upper() if mm.group(3) else "UZS"
            if cur in RATES and target in RATES:
                total = amount * RATES[cur] / RATES[target]
                e = EMOJI.get(cur, "")
                if target == "UZS":
                    bot.reply_to(m, f"{e} {amount:g} {cur} = {total:,.0f} so'm{FOOTER}", reply_markup=REMOVE)
                else:
                    te = EMOJI.get(target, "")
                    bot.reply_to(m, f"{e} {amount:g} {cur} = {total:,.2f} {te} {target}{FOOTER}", reply_markup=REMOVE)
                return

        if low in ["/start", "start", "salom", "hi"]:
            bot.reply_to(m, "Salom! Yoz: USD, 82 GBP, 100 USD to EUR, TON, GRAM\nHisob: 5+5, 2*2" + FOOTER, reply_markup=REMOVE)
            return
    except:
        pass

while True:
    try:
        bot.infinity_polling(skip_pending=True)
    except:
        time.sleep(5)
