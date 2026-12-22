#!/usr/bin/env python3
"""StockVersity independent vertical pictorial market snapshot."""
import json, os, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO

IST = timezone(timedelta(hours=5, minutes=30))
ASSETS = [
    ("NIFTY 50", "^NSEI", "INDIA"), ("SENSEX", "^BSESN", "INDIA"),
    ("INDIA VIX", "^INDIAVIX", "INDIA"), ("S&P 500", "^GSPC", "GLOBAL"),
    ("NASDAQ", "^IXIC", "GLOBAL"), ("NIKKEI 225", "^N225", "GLOBAL"),
    ("HANG SENG", "^HSI", "GLOBAL"), ("GOLD", "GC=F", "COMMODITIES"),
    ("BRENT", "BZ=F", "COMMODITIES"), ("BITCOIN", "BTC-USD", "COMMODITIES"),
    ("USD/INR", "INR=X", "CURRENCY"), ("DOLLAR INDEX", "DX-Y.NYB", "CURRENCY"),
]

def fetch(symbol):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(symbol, safe="") + "?range=5d&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 StockVersity/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        obj = json.loads(r.read().decode())
    meta = obj["chart"]["result"][0]["meta"]
    price = meta.get("regularMarketPrice")
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")
    if price is None or not prev:
        raise ValueError("quote unavailable")
    ts = meta.get("regularMarketTime")
    stamp = datetime.fromtimestamp(ts, IST).strftime("%H:%M IST") if ts else "time n/a"
    return float(price), (float(price)/float(prev)-1)*100, stamp

def font(size, bold=False):
    candidates = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in candidates:
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return ImageFont.load_default()

def main():
    now = datetime.now(IST)
    data = {}
    for name, symbol, group in ASSETS:
        try: data[name] = fetch(symbol)
        except Exception: data[name] = None

    W, H = 1080, 1700
    im = Image.new("RGB", (W,H), "#081522")
    d = ImageDraw.Draw(im)
    f_title, f_sub, f_head, f_name, f_val, f_small = font(54,True), font(28,True), font(25,True), font(22,True), font(28,True), font(16)
    d.text((62,48), "STOCKVERSITY", font=f_title, fill="#F5F8FC")
    d.text((64,122), "AFTER-MARKET DASHBOARD", font=f_sub, fill="#66C7FF")
    d.text((1015,60), now.strftime("%d %b %Y"), font=font(22,True), fill="#C1D0DF", anchor="ra")
    d.text((1015,100), now.strftime("%H:%M IST"), font=f_small, fill="#91A8BE", anchor="ra")

    groups = [("INDIAN INDICES",["NIFTY 50","SENSEX","INDIA VIX"]),
              ("GLOBAL MARKETS",["S&P 500","NASDAQ","NIKKEI 225","HANG SENG"]),
              ("COMMODITIES & CRYPTO",["GOLD","BRENT","BITCOIN"]),
              ("CURRENCY WATCH",["USD/INR","DOLLAR INDEX"])]
    y = 205
    for heading, names in groups:
        d.text((64,y), heading, font=f_head, fill="#66C7FF")
        y += 48
        for i in range(0,len(names),2):
            pair = names[i:i+2]
            for j,name in enumerate(pair):
                x = 64 + j*490
                x2 = x+455
                d.rounded_rectangle((x,y,x2,y+150), radius=22, fill="#12243A", outline="#29435F", width=2)
                d.text((x+24,y+18),name,font=f_name,fill="#B9C9DA")
                item=data[name]
                if item is None:
                    d.text((x+24,y+66),"DATA UNAVAILABLE",font=f_val,fill="#9AAABD")
                else:
                    price,change,stamp=item
                    color="#35D39A" if change>=0 else "#FF6B70"
                    sign="+" if change>=0 else ""
                    ptxt=f"{price:,.2f}" if abs(price)<100000 else f"{price:,.0f}"
                    d.text((x+24,y+62),ptxt,font=f_val,fill="#FFFFFF")
                    d.text((x2-22,y+68),f"{sign}{change:.2f}%",font=font(23,True),fill=color,anchor="ra")
                    d.text((x+24,y+116),f"Quote: {stamp}",font=f_small,fill="#8197AE")
            y += 168
        y += 22

    d.rounded_rectangle((64, y, 1016, y+112), radius=20, fill="#102033", outline="#29435F", width=2)
    d.text((90,y+18),"FII / DII CASH DATA",font=f_name,fill="#FFC66D")
    d.text((90,y+58),"Not connected in V1 — no figures estimated.",font=f_small,fill="#C1D0DF")
    d.text((64,H-82),"Source: Yahoo Finance chart feed • Quotes may be delayed",font=f_small,fill="#8197AE")
    d.text((64,H-52),"Informational only. Verify with your broker before trading.",font=f_small,fill="#8197AE")
    d.text((1016,H-52),"StockVersity",font=font(20,True),fill="#66C7FF",anchor="ra")

    out=BytesIO()
    im.save(out,format="PNG",optimize=True)
    out.seek(0)
    token=os.environ["TELEGRAM_BOT_TOKEN"]; chat=os.environ["TELEGRAM_CHAT_ID"]
    boundary="----StockVersityBoundary7MA4YWxkTrZu0gW"
    parts=[]
    for k,v in [("chat_id",chat),("caption",f"📊 StockVersity After-Market Dashboard | {now:%d %b %Y, %H:%M IST}\nIndependent V1 snapshot. FII/DII data not connected yet.")]:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"stockversity.png\"\r\nContent-Type: image/png\r\n\r\n".encode()+out.read()+b"\r\n")
    body=b"".join(parts)+f"--{boundary}--\r\n".encode()
    req=urllib.request.Request(f"https://api.telegram.org/bot{token}/sendPhoto",data=body,
        headers={"Content-Type":f"multipart/form-data; boundary={boundary}"},method="POST")
    with urllib.request.urlopen(req,timeout=40) as r: result=json.loads(r.read().decode())
    if not result.get("ok"): raise RuntimeError("Telegram image delivery not confirmed")
    print("Pictorial StockVersity report delivered.")

if __name__=="__main__": main()
