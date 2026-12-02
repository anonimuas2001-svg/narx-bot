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
        j = requests.get("https://open.er-api.com/v6/latest/USD", timeout=8).json()
        u = float(j["rates"]["UZS"])
        RATES["USD"] = u
        RATES["USDT"] = u
        RATES["EUR"] = u / float(j["rates"]["EUR"])
        RATES["GBP"] = u / float(j["rates"]["GBP"])
        RATES["UZS"] = 1
        try:
            b = requests.get('https://api.binance.com/api/v3/ticker/price?symbols=["TONUSDT","GRAMUSDT"]', timeout=8).json()
            if isinstance(b, list):
                for x in b:
                    p = float(x["price"]) * u
                    if x["symbol"] == "TONUSDT": RATES["TON"] = p
                    if x["symbol"] == "GRAMUSDT": RATES["GRAM"] = p
        except:
            try:
                c = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=the-open-network,gram&vs_currencies=usd", timeout=8).json()
                if "the-open-network" in c: RATES["TON"] = float(c["the-open-network"]["usd"]) * u
                if "gram" in c: RATES["GRAM"] = float(c["gram"]["usd"]) * u
            except:
                pass
        LAST = time.time()
    except:
        pass

# Birinchi marta tezda yuklaymiz
update()
def auto():
    while True:
        time.sleep(60)
        update()
threading.Thread(target=auto, daemon=True).start()

EMOJI = {"USD":"💵","EUR":"💶","GBP":"💷","USDT":"💲","TON":"💎","GRAM":"💎","UZS":"🇺🇿"}
FOOTER = "\n\nHisobchi : @Narx_calc_bot"
REMOVE = types.ReplyKeyboardRemove()

@bot.message_handler(func=lambda m: True)
def all_msg(m):
    try:
        t = (m.text or "").strip()
        if not t: return
        low = t.lower().replace(",", ".")
        # Faqat 60 soniya o'tgan bo'lsa yangilaydi, bo'lmasa tez javob beradi - qotmaydi
        if time.time() - LAST > 60:
            threading.Thread(target=update, daemon=True).start()

        if re.fullmatch(r"[0-9\s\.\+\-\*\/x×÷\(\)]+", low) and any(c in low for c in ["+", "-", "*", "/", "x", "×", "÷"]):
            try:
                expr = low.replace("x", "*").replace("×", "*").replace("÷", "/")
                res = eval(expr, {"__builtins__": {}})
                if isinstance(res, float) and res.is_integer(): res = int(res)
                bot.reply_to(m, f"{t} = {res}{FOOTER}", reply_markup=REMOVE)
                return
            except:
                pass

        mm = re.search(r"(\d+(?:\.\d+)?)?\s*(usd|eur|gbp|usdt|ton|gram|uzs)\s*(?:to|ga|da|->|/)?\s*(usd|eur|gbp|usdt|ton|gram|uzs)?", low)
        if mm:
            amount = float(mm.group(1)) if mm.group(1) else 1
            cur = mm.group(2).upper()
            target = mm.group(3).upper() if mm.group(3) else "UZS"
            # Narx bo'lmasa ham qotmaydi - eski narxni chiqaradi, "noma'lum" demaydi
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
            bot.reply_to(m, "Salom! Yoz: USD, EUR, GBP, USDT, TON, GRAM\nHisob: 5+5, 2*2" + FOOTER, reply_markup=REMOVE)
            return
    except:
        pass

while True:
    try:
        bot.infinity_polling(skip_pending=True)
    except:
        time.sleep(5)
