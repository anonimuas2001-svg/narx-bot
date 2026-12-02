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

RATES = {}
LAST = 0

def update():
    global LAST
    try:
        # Pul - open.er-api.com
        j = requests.get("https://open.er-api.com/v6/latest/USD", timeout=15).json()
        u = float(j["rates"]["UZS"])
        RATES["USD"] = u
        RATES["USDT"] = u
        RATES["EUR"] = u / float(j["rates"]["EUR"])
        RATES["GBP"] = u / float(j["rates"]["GBP"])
        RATES["UZS"] = 1

        # Kripto - 1: 【entity-Binance¦canonical_name=Binance】
        got = False
        try:
            b = requests.get('https://api.binance.com/api/v3/ticker/price?symbols=["TONUSDT","GRAMUSDT","BTCUSDT","NOTUSDT","HMSTRUSDT"]', timeout=10).json()
            if isinstance(b, list):
                for x in b:
                    p = float(x["price"]) * u
                    if x["symbol"] == "TONUSDT": RATES["TON"] = p
                    if x["symbol"] == "GRAMUSDT": RATES["GRAM"] = p
                    if x["symbol"] == "BTCUSDT": RATES["BTC"] = p
                    if x["symbol"] == "NOTUSDT": RATES["NOT"] = p
                    if x["symbol"] == "HMSTRUSDT": RATES["HMSTR"] = p
                if "BTC" in RATES and "TON" in RATES:
                    got = True
        except:
            pass

        # Kripto - 2: CoinGecko (Binance ishlamasa)
        if not got:
            try:
                c = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=the-open-network,bitcoin,notcoin,hamster-kombat,gram&vs_currencies=usd", timeout=15).json()
                if "the-open-network" in c: RATES["TON"] = float(c["the-open-network"]["usd"]) * u
                if "gram" in c: RATES["GRAM"] = float(c["gram"]["usd"]) * u
                if "bitcoin" in c: RATES["BTC"] = float(c["bitcoin"]["usd"]) * u
                if "notcoin" in c: RATES["NOT"] = float(c["notcoin"]["usd"]) * u
                if "hamster-kombat" in c: RATES["HMSTR"] = float(c["hamster-kombat"]["usd"]) * u
                if "BTC" in RATES:
                    got = True
            except:
                pass

        # Kripto - 3: Bybit (ikkisi ham ishlamasa)
        if not got:
            try:
                for sym, key in [("TONUSDT","TON"), ("BTCUSDT","BTC"), ("NOTUSDT","NOT"), ("HMSTRUSDT","HMSTR")]:
                    y = requests.get(f"https://api.bybit.com/v5/market/tickers?category=spot&symbol={sym}", timeout=10).json()
                    RATES[key] = float(y["result"]["list"][0]["lastPrice"]) * u
                if "TON" in RATES:
                    RATES["GRAM"] = RATES["TON"]
            except:
                pass

        LAST = time.time()
        return True
    except:
        return False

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

        # Pul: USD, 82 GBP, 100 USD to EUR, TON, GRAM, BTC
        mm = re.search(r"(\d+(?:\.\d+)?)?\s*(usd|eur|gbp|usdt|ton|btc|not|hmstr|gram|uzs)\s*(?:to|ga|da|->|/)?\s*(usd|eur|gbp|usdt|ton|btc|not|hmstr|gram|uzs)?", low)
        if mm:
            amount = float(mm.group(1)) if mm.group(1) else 1
            cur = mm.group(2).upper()
            target = mm.group(3).upper() if mm.group(3) else "UZS"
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
