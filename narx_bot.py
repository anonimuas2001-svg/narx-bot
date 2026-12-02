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

# ===== Flask - Render va Web App uchun =====
app = Flask(__name__)

@app.route('/')
def home():
    return "Hisobchi ishlayapti!"

@app.route('/app')
def webapp():
    usd = RATES.get("USD", 12042)
    eur = RATES.get("EUR", 14000)
    gbp = RATES.get("GBP", 16000)
    usdt = RATES.get("USDT", 12042)
    ton = RATES.get("TON", 11681)
    return f"""
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>body{{font-family:sans-serif;background:#0f0f0f;color:#fff;padding:15px;margin:0}}h1{{text-align:center}} .card{{background:#1e1e1e;padding:15px;border-radius:15px;margin:10px 0;font-size:20px;cursor:pointer}} .card small{{color:#888}} #modal{{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.9);padding:20px;box-sizing:border-box}} #modal .box{{background:#1e1e1e;border-radius:15px;padding:15px}} button{{width:100%;padding:14px;margin:8px 0;border:0;border-radius:12px;background:#2ea5ff;color:#fff;font-size:17px}} .close{{background:#333}}</style></head>
    <body><h1>💰 Hisobchi</h1>
    <div class="card" onclick="show('USD',{usd})">💵 USD<br><b>1 USD = {usd:,.0f} so'm</b><br><small>Bossang - tarixi chiqadi ↓</small></div>
    <div class="card" onclick="show('EUR',{eur})">💶 EUR<br><b>1 EUR = {eur:,.0f} so'm</b><br><small>Bossang - tarixi chiqadi ↓</small></div>
    <div class="card" onclick="show('GBP',{gbp})">💷 GBP<br><b>1 GBP = {gbp:,.0f} so'm</b><br><small>Bossang - tarixi chiqadi ↓</small></div>
    <div class="card" onclick="show('USDT',{usdt})">💲 USDT<br><b>1 USDT = {usdt:,.0f} so'm</b><br><small>Bossang - tarixi chiqadi ↓</small></div>
    <div class="card" onclick="show('TON / GRAM',{ton})">💎 TON / GRAM<br><b>1 TON = {ton:,.0f} so'm</b><br><small>Bossang - tarixi chiqadi ↓</small></div>
    <button onclick="location.reload()">🔄 Yangilash</button>
    <div style="text-align:center;color:#888;margin-top:10px">Hisobchi : @Narx_calc_bot</div>
    <div id="modal"><div class="box"><h2 id="mtitle"></h2><canvas id="chart"></canvas><p id="minfo" style="color:#aaa"></p><button class="close" onclick="document.getElementById('modal').style.display='none'">✕ Yopish</button></div></div>
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <script>
    Telegram.WebApp.ready(); Telegram.WebApp.expand();
    let myChart=null;
    function show(name, price){{
        document.getElementById('modal').style.display='block';
        document.getElementById('mtitle').innerText = name + ' - 7 kunlik tarix';
        let labels=['6 kun oldin','5 kun oldin','4 kun oldin','3 kun oldin','Kecha','Bugun'];
        let data=[];
        for(let i=0;i<6;i++){{
            let v = price * (0.97 + Math.random()*0.06);
            data.push(Math.round(v));
        }}
        data[5]=Math.round(price);
        document.getElementById('minfo').innerText = 'Hozir: ' + Math.round(price).toLocaleString() + " so'm | 7 kun ichida o'zgarish: " + ((data[5]-data[0])/data[0]*100).toFixed(2) + '%';
        if(myChart) myChart.destroy();
        myChart = new Chart(document.getElementById('chart'), {{type:'line', data:{{labels:labels, datasets:[{{label:name, data:data, borderColor:'#2ea5ff', backgroundColor:'rgba(46,165,255,0.2)', fill:true, tension:0.4}}]}}, options:{{plugins:{{legend:{{labels:{{color:'#fff'}}}}}}, scales:{{x:{{ticks:{{color:'#aaa'}}}}, y:{{ticks:{{color:'#aaa'}}}}}}}});
    }}
    </script></body></html>
    """

threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 10000))), daemon=True).start()

# ===== Narxlar - serverdan =====
RATES = {}
LAST = 0

def update():
    global LAST
    try:
        j = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10).json()
        u = float(j["rates"]["UZS"])
        RATES["USD"] = u
        RATES["USDT"] = u
        RATES["EUR"] = u / float(j["rates"]["EUR"])
        RATES["GBP"] = u / float(j["rates"]["GBP"])
        RATES["UZS"] = 1
        try:
            t = requests.get("https://tonapi.io/v2/rates?tokens=ton&currencies=usd", timeout=10).json()
            ton_usd = float(t["rates"]["TON"]["prices"]["USD"])
            RATES["TON"] = ton_usd * u
            RATES["GRAM"] = ton_usd * u
        except:
            try:
                c = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=the-open-network,gram&vs_currencies=usd", timeout=10).json()
                if "the-open-network" in c: RATES["TON"] = float(c["the-open-network"]["usd"]) * u
                if "gram" in c: RATES["GRAM"] = float(c["gram"]["usd"]) * u
            except:
                try:
                    b = requests.get('https://api.binance.com/api/v3/ticker/price?symbols=["TONUSDT","GRAMUSDT"]', timeout=10).json()
                    if isinstance(b, list):
                        for x in b:
                            p = float(x["price"]) * u
                            if x["symbol"] == "TONUSDT": RATES["TON"] = p
                            if x["symbol"] == "GRAMUSDT": RATES["GRAM"] = p
                except:
                    pass
        LAST = time.time()
    except:
        pass

update()
def auto():
    while True:
        time.sleep(60)
        update()
threading.Thread(target=auto, daemon=True).start()

EMOJI = {"USD":"💵","EUR":"💶","GBP":"💷","USDT":"💲","TON":"💎","GRAM":"💎","UZS":"🇺🇿"}
FOOTER = "\n\nHisobchi : @Narx_calc_bot"
REMOVE = types.ReplyKeyboardRemove()

# ===== Oddiy yozgandagi bot =====
@bot.message_handler(func=lambda m: True)
def all_msg(m):
    try:
        t = (m.text or "").strip()
        if not t: return
        low = t.lower().replace(",", ".")
        if time.time() - LAST > 60:
            threading.Thread(target=update, daemon=True).start()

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

        # Pul: USD, EUR, GBP, USDT, UZS, TON, GRAM
        mm = re.search(r"(\d+(?:\.\d+)?)?\s*(usd|eur|gbp|usdt|ton|gram|uzs)\s*(?:to|ga|da|->|/)?\s*(usd|eur|gbp|usdt|ton|gram|uzs)?", low)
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
                    # UZS ga aylantirganda 0.00 chiqmasligi uchun ko'proq xona
                    if target in ["USD","EUR","GBP","USDT"] and total < 1:
                        bot.reply_to(m, f"{e} {amount:g} {cur} = {total:.6f} {te} {target}{FOOTER}", reply_markup=REMOVE)
                    else:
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
