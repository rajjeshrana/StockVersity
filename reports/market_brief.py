#!/usr/bin/env python3
"""StockVersity handwritten notebook-style vertical market report."""
import json, os, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO

IST = timezone(timedelta(hours=5, minutes=30))
ASSETS = [
    ("NIFTY 50", "^NSEI"), ("SENSEX", "^BSESN"), ("INDIA VIX", "^INDIAVIX"),
    ("S&P 500", "^GSPC"), ("NASDAQ", "^IXIC"), ("NIKKEI 225", "^N225"),
    ("HANG SENG", "^HSI"), ("GOLD", "GC=F"), ("BRENT", "BZ=F"),
    ("BITCOIN", "BTC-USD"), ("USD/INR", "INR=X"), ("DOLLAR INDEX", "DX-Y.NYB"),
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

def load_font(size, bold=False):
    path = "/tmp/stockversity_hand.ttf" if bold else "/tmp/stockversity_note.ttf"
    url = ("https://raw.githubusercontent.com/google/fonts/main/ofl/caveat/Caveat%5Bwght%5D.ttf" if bold
           else "https://raw.githubusercontent.com/google/fonts/main/ofl/patrickhand/PatrickHand-Regular.ttf")
    try:
        if not os.path.exists(path):
            req = urllib.request.Request(url, headers={"User-Agent":"StockVersity"})
            with urllib.request.urlopen(req, timeout=15) as r:
                open(path,"wb").write(r.read())
        return ImageFont.truetype(path, size)
    except Exception:
        fallback = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        try: return ImageFont.truetype(fallback,size)
        except OSError: return ImageFont.load_default()

def main():
    now = datetime.now(IST)
    data = {}
    for name,symbol in ASSETS:
        try: data[name] = fetch(symbol)
        except Exception: data[name] = None

    W,H = 1080,1700
    im = Image.new("RGB",(W,H),"#F8F2E5")
    d = ImageDraw.Draw(im)
    # notebook ruling and left margin
    for yy in range(105,H-95,54):
        d.line((42,yy,W-42,yy),fill="#D8E2E7",width=2)
    d.line((92,30,92,H-35),fill="#E7A2A2",width=3)
    title=load_font(76,True); hand=load_font(43,True); note=load_font(34); small=load_font(23)
    d.text((130,35),"StockVersity",font=title,fill="#173B5B",stroke_width=1,stroke_fill="#173B5B")
    d.text((134,112),"After-market notes",font=hand,fill="#147FA6")
    d.text((940,68),now.strftime("%d %b %Y"),font=small,fill="#526779",anchor="ra")
    d.text((940,101),now.strftime("%H:%M IST"),font=small,fill="#526779",anchor="ra")
    d.line((130,168,940,168),fill="#147FA6",width=4)

    groups=[("Indian indices",["NIFTY 50","SENSEX","INDIA VIX"]),
            ("Global markets",["S&P 500","NASDAQ","NIKKEI 225","HANG SENG"]),
            ("Commodities & crypto",["GOLD","BRENT","BITCOIN"]),
            ("Currency watch",["USD/INR","DOLLAR INDEX"])]
    y=190
    for heading,names in groups:
        d.text((130,y),heading,font=hand,fill="#147FA6")
        y+=48
        for name in names:
            item=data[name]
            d.text((150,y),name,font=note,fill="#24394B")
            if item is None:
                d.text((910,y),"Data unavailable",font=small,fill="#78858D",anchor="ra")
            else:
                price,change,stamp=item
                ptxt=f"{price:,.2f}" if abs(price)<100000 else f"{price:,.0f}"
                d.text((440,y),ptxt,font=note,fill="#172D42")
                col="#17834D" if change>=0 else "#C33E43"
                sign="+" if change>=0 else ""
                d.text((700,y),f"{sign}{change:.2f}%",font=hand,fill=col)
                d.text((920,y+10),stamp,font=small,fill="#657783",anchor="ra")
            y+=48
        y+=12

    d.rounded_rectangle((130,y+4,940,y+104),radius=12,fill="#FFF5D9",outline="#D6B65C",width=2)
    d.text((155,y+13),"FII / DII cash data",font=hand,fill="#9A681B")
    d.text((155,y+58),"Not connected in V1 — no figures estimated.",font=small,fill="#5B5B50")
    d.text((130,H-82),"Source: Yahoo Finance • Quotes may be delayed",font=small,fill="#657783")
    d.text((130,H-48),"Verify with your broker before trading.",font=small,fill="#657783")
    d.text((940,H-48),"StockVersity ♥",font=hand,fill="#147FA6",anchor="ra")
    # subtle second watermark
    d.text((800,825),"StockVersity ♥",font=small,fill="#C7D3D6")

    out=BytesIO(); im.save(out,format="JPEG",quality=92,optimize=True); out.seek(0)
    token=os.environ["TELEGRAM_BOT_TOKEN"]; chat=os.environ["TELEGRAM_CHAT_ID"]
    boundary="----StockVersityHandwrittenBoundary"
    caption=f"📒 StockVersity handwritten after-market sheet | {now:%d %b %Y, %H:%M IST}\nIndependent V1 snapshot. FII/DII figures are not connected yet."
    parts=[]
    for k,v in [("chat_id",chat),("caption",caption)]:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"stockversity_handwritten.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode()+out.read()+b"\r\n")
    body=b"".join(parts)+f"--{boundary}--\r\n".encode()
    req=urllib.request.Request(f"https://api.telegram.org/bot{token}/sendPhoto",data=body,headers={"Content-Type":f"multipart/form-data; boundary={boundary}"},method="POST")
    with urllib.request.urlopen(req,timeout=40) as r: result=json.loads(r.read().decode())
    if not result.get("ok"): raise RuntimeError("Telegram image delivery not confirmed")
    print("Handwritten StockVersity JPEG delivered.")

if __name__=="__main__": main()
