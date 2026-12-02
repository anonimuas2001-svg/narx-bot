import telebot
from telebot import types
import requests
import re
import threading
import time
import ast
import operator
import os
from flask import Flask

TOKEN = os.getenv("9200511422:AAHGotgOyn5-ljbRuuFs5uDGhPAp_tNhAL0")
bot = telebot.TeleBot(TOKEN)

app = Flask(__name__)
@app.route('/')
def home():
    return "Hisobchi ishlayapti!"
import threading
threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 10000))), daemon=True).start()

CACHE = {"rates": None, "rates_usd": None, "usd_uzs": 0, "last_update": "—"}

def update_rates():
    while True:
        try:
            cbu = requests.get("https://cbu.uz/uz/arkhiv-kursov-valyut/json/", timeout=10).json()
            fiat = {"UZS": 1}
            for x in cbu:
                if x['Ccy'] in ['USD', 'EUR', 'GBP']:
                    fiat[x['Ccy']] = float(x['Rate'])
            cg = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=toncoin,tether,bitcoin,notcoin,hamster-kombat,gram&vs_currencies=usd", timeout=10).json()
            crypto_usd = {
                "TON": cg.get('toncoin', {}).get('usd', 0),
                "USDT": cg.get('tether', {}).get('usd', 1),
                "BTC": cg.get('bitcoin', {}).get('usd', 0),
                "NOT": cg.get('notcoin', {}).get('usd', 0),
                "HMSTR": cg.get('hamster-kombat', {}).get('usd', 0),
                "GRAM": cg.get('gram', {}).get('usd', 0),
            }
            if crypto_usd["GRAM"] == 0:
                crypto_usd["GRAM"] = crypto_usd["TON"]
            usd_uzs = fiat['USD']
            rates = {**fiat}
            for k, v in crypto_usd.items():
                rates[k] = v * usd_uzs
            rates_usd = {}
            for k, v in fiat.items():
                rates_usd[k] = v / usd_uzs
            for k, v in crypto_usd.items():
                rates_usd[k] = v
            rates_usd['UZS'] = 1 / usd_uzs
            CACHE.update({"rates": rates, "rates_usd": rates_usd, "usd_uzs": usd_uzs, "last_update": time.strftime("%H:%M:%S")})
            print(f"✅ Yangilandi {CACHE['last_update']}")
        except Exception as e:
            print("Xato:", e)
        time.sleep(60)

threading.Thread(target=update_rates, daemon=True).start()
time.sleep(2)

ALL = ["USD", "EUR", "GBP", "UZS", "USDT", "TON", "BTC", "NOT", "HMSTR", "GRAM"]
EMOJI = {"USD": "💵", "EUR": "💶", "GBP": "💷", "UZS": "🇺🇿", "USDT": "💲", "TON": "💎", "BTC": "🟠", "NOT": "⚫️", "HMSTR": "🐹", "GRAM": "💎"}
ALIASES = {"HMSTER": "HMSTR", "HAMSTER": "HMSTR", "SOM": "UZS", "SUM": "UZS", "DOLLAR": "USD", "EURO": "EUR", "BAKS": "USD", "TONCOIN": "TON", "BITCOIN": "BTC"}

def safe_calc(expr):
    expr = expr.replace("×", "*").replace("x", "*").replace("÷", "/").replace(",", ".")
    if not re.match(r"^[\d\s\+\-\*\/\(\)\.]+$", expr):
        return None
    try:
        def eval_node(node):
            if isinstance(node, ast.Expression):
                return eval_node(node.body)
            elif isinstance(node, ast.Constant):
                return float(node.value)
            elif isinstance(node, ast.Num):
                return float(node.n)
            elif isinstance(node, ast.BinOp):
                left = eval_node(node.left)
                right = eval_node(node.right)
                ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow}
                return ops[type(node.op)](left, right)
            elif isinstance(node, ast.UnaryOp):
                val = eval_node(node.operand)
                return -val if isinstance(node.op, ast.USub) else val
            else:
                raise ValueError
        result = eval_node(ast.parse(expr, mode='eval'))
        if result == int(result):
            return f"{int(result):,}".replace(",", " ")
        else:
            return f"{result:,.2f}".replace(",", " ")
    except:
        return None

def menu():
    m = types.InlineKeyboardMarkup(row_width=2)
    for cur in ["USD", "EUR", "GBP", "USDT", "TON", "BTC", "NOT", "HMSTR", "GRAM"]:
        m.add(types.InlineKeyboardButton(f"{EMOJI[cur]} {cur} → UZS", callback_data=f"to_uzs_{cur}"))
    m.add(types.InlineKeyboardButton("📊 HAMMASI → UZS", callback_data="all_uzs"))
    m.add(types.InlineKeyboardButton("🧮 Kalkulyator", callback_data="calc_info"))
    return m

def get_one(cur):
    r = CACHE["rates"]
    if not r:
        return "Hozir yangilanmoqda, 10 soniyadan keyin yana yozing."
    if cur == "UZS":
        return "🇺🇿 1 UZS = 1 so'm"
    return f"{EMOJI.get(cur,'')} **1 {cur} = {r[cur]:,.2f} so'm**\n1 {cur} = {CACHE['rates_usd'][cur]:.6f} $\nYangilangan: {CACHE['last_update']}"

def format_all():
    r = CACHE["rates"]
    txt = f"📊 **HAMMASI → SO'M**\nYangilangan: {CACHE['last_update']}\n\n"
    for cur in ["USD", "EUR", "GBP", "USDT", "TON", "BTC", "NOT", "HMSTR", "GRAM"]:
        txt += f"{EMOJI[cur]} 1 {cur} = {r[cur]:,.2f} so'm\n"
    return txt

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id,
        "Salom! 👋\n\n**Hisobchi** — @Narx_calc_bot\nHar 1 daqiqada yangilanadi.\n\nValyuta:\n`USD` → narxi chiqadi\n`100 USD to UZS` → hisoblaydi\n\nKalkulyator:\n`5+5` → 10\n`20÷4` → 5\n`5×5` → 25\n\nGuruhda @ yozish shart emas.",
        reply_markup=menu())

@bot.message_handler(commands=['kurs', 'narx', 'price', 'hisobchi'])
def kurs_cmd(message):
    bot.send_message(message.chat.id, format_all(), reply_markup=menu(), parse_mode="Markdown")

@bot.message_handler(func=lambda m: True, content_types=['text'])
def handle_all(message):
    txt_raw = (message.text or "").strip()
    if not txt_raw or txt_raw.startswith("/"):
        return
    txt = re.sub(r"@\w+", "", txt_raw.upper()).strip()
    has_currency = any(c in txt for c in ALL)
    if not has_currency and re.search(r"\d\s*[\+\-\*\/×÷]\s*\d", txt):
        res = safe_calc(txt_raw)
        if res is not None:
            bot.reply_to(message, f"🧮 **{txt_raw} = {res}**\nHisobchi • @Narx_calc_bot", parse_mode="Markdown")
            return
    m1 = re.search(r"([\d.,]+)\s*([A-Z]+)\s*(?:TO|->|>|GA)?\s*([A-Z]+)", txt)
    if m1:
        try:
            amount = float(m1.group(1).replace(",", "."))
            f = ALIASES.get(m1.group(2), m1.group(2))
            t = ALIASES.get(m1.group(3), m1.group(3))
            if f in ALL and t in ALL:
                r = CACHE["rates"]; ru = CACHE["rates_usd"]
                usd_val = amount * ru[f]
                res = usd_val * r["USD"] if t == "UZS" else usd_val / ru[t]
                res_str = f"{res:,.0f}" if res >= 1000 else f"{res:,.2f}" if res >= 1 else f"{res:.6f}"
                bot.reply_to(message, f"{EMOJI.get(f,'')} **{amount:,.0f} {f} = {res_str} {t}**\nYangilangan: {CACHE['last_update']}\nHisobchi • @Narx_calc_bot", parse_mode="Markdown")
                return
        except:
            pass
    words = re.findall(r"[A-Z]+", txt)
    found = []
    for w in words:
        w2 = ALIASES.get(w, w)
        if w2 in ALL and w2 not in found:
            found.append(w2)
    if len(txt.split()) <= 3 and len(found) == 1:
        bot.reply_to(message, get_one(found[0]) + "\nHisobchi • @Narx_calc_bot", reply_markup=menu(), parse_mode="Markdown")
        return
    if len(txt.split()) <= 3 and len(found) == 2:
        f, t = found
        r = CACHE["rates"]; ru = CACHE["rates_usd"]
        usd_val = 1 * ru[f]
        res = usd_val * r["USD"] if t == "UZS" else usd_val / ru[t]
        bot.reply_to(message, f"{EMOJI.get(f,'')} **1 {f} = {res:,.2f} {t}**\nYangilangan: {CACHE['last_update']}\nHisobchi • @Narx_calc_bot", parse_mode="Markdown")
        return

@bot.callback_query_handler(func=lambda c: True)
def cb(call):
    if call.data == "calc_info":
        bot.send_message(call.message.chat.id, "🧮 **Hisobchi Kalkulyatori**\n\nShunchaki yoz:\n`5+5`\n`100-20`\n`20÷4`\n`5×5` yoki `5*5`\n`100+50*2`\n\nHisobchi • @Narx_calc_bot")
    elif call.data.startswith("to_uzs_"):
        cur = call.data.replace("to_uzs_", "")
        bot.send_message(call.message.chat.id, get_one(cur) + "\nHisobchi • @Narx_calc_bot", reply_markup=menu(), parse_mode="Markdown")
    elif call.data == "all_uzs":
        bot.send_message(call.message.chat.id, format_all() + "\nHisobchi • @Narx_calc_bot", reply_markup=menu(), parse_mode="Markdown")

while True:
    try:
        print("Hisobchi ishga tushdi...")
        bot.polling(none_stop=True, timeout=60)
    except Exception as e:
        print("Hisobchi to'xtadi, 5 soniyadan keyin qayta yonadi:", e)
        time.sleep(5)
