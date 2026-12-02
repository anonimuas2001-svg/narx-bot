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

# Boshlang'ich narx YO'Q - hammasini serverdan olamiz, yolg'on narx chiqmasligi uchun
RATES = {}
LAST = 0

def update():
    global LAST
    try:
        # 1. Fiat - open.er-api.com serveridan
        j = requests.get("https://open.er-api.com/v6/latest/USD", timeout=15).json()
        u = float(j["rates"]["UZS"])
        RATES["USD"] = u
        RATES["USDT"] = u
        RATES["EUR"] = u / float(j["rates"]["EUR"])
        RATES["GBP"] = u / float(j["rates"]["GBP"])
        RATES["UZS"] = 1
        # 2. Kripto - 【entity-Binance¦canonical_name=Binance】 serveridan
        try:
            b = requests.get('https://api.binance.com/api/v3/ticker/price?symbols=["TONUSDT","GRAMUSDT","BTCUSDT","NOTUSDT","HMSTRUSDT"]', timeout=15).json()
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
        return True
    except:
        return False

# Serverdan narx kelmaguncha kutamiz - yolg'on narx chiqmasligi uchun
for _ in range(5):
    if update() and "BTC" in RATES and "TON" in RATES:
        break
    time.sleep(2)

def auto():
    while True:
        time.sleep(60)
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

        # Pul
        mm = re.search(r"(\d+(?:\.\d+)?)?\s*(usd|eur|gbp|usdt|ton|btc|not|hmstr|gram|uzs)\s*(?:to|ga|da|->|/)?\s*(usd|eur|gbp|usdt|ton|btc|not|hmstr|gram|uzs)?", low)
        if mm:
            amount = float(mm.group(1)) if mm.group(1) else 1
            cur = mm.group(2).upper()
            target = mm.group(3).upper() if mm.group(3) else "UZS"
            # Agar narx hali serverdan kelmagan bo'lsa - yolg'on chiqarmaydi
            if cur not in RATES or target not in RATES:
                bot.reply_to(m, f"Hozir narx yangilanmoqda, 10 soniyadan keyin qayta yoz.{FOOTER}", reply_markup=REMOVE)
                return
            total = amount * RATES[cur] / RATES[target]
            e = EMOJI.get(cur, "")
            if target == "UZS":
                bot.reply_to(m, f"{e} {amount:g} {cur} = {total:,.0f} so'm{FOOTER}", reply_markup=REMOVE)
            else:
                te = EMOJI.get(target, "")
                bot.reply_to(m, f"{e} {amount:g} {cur} = {total:,.2f} {te} {target}{FOOTER}", reply_markup=REMOVE)
            return

        if low in ["/start", "start", "salom", "hi"]:
            bot.reply_to(m, "Salom! Yoz: USD, 82 GBP, 100 USD to EUR, TON, GRAM, BTC\nHisob: 5+5, 2*2" + FOOTER, reply_markup=REMOVE)
            return
    except:
        pass

while True:
    try:
        bot.infinity_polling(skip_pending=True)
    except:
        time.sleep(5)
