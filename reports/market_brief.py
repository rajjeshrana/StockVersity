#!/usr/bin/env python3
"""StockVersity independent after-market report: navy/cyan market review."""
import json, os, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO

IST = timezone(timedelta(hours=5, minutes=30))
INDICES = [
    ("NIFTY 50","^NSEI"),("SENSEX","^BSESN"),("INDIA VIX","^INDIAVIX"),
]
SECTORS = [
    ("BANK","^NSEBANK"),("IT","^CNXIT"),("AUTO","^CNXAUTO"),
    ("PHARMA","^CNXPHARMA"),("METAL","^CNXMETAL"),("FMCG","^CNXFMCG"),
    ("REALTY","^CNXREALTY"),("ENERGY","^CNXENERGY"),
]
GLOBAL = [
    ("S&P 500","^GSPC"),("NASDAQ","^IXIC"),("NIKKEI 225","^N225"),
    ("HANG SENG","^HSI"),("GOLD","GC=F"),("BRENT","BZ=F"),
    ("USD/INR","INR=X"),("BITCOIN","BTC-USD"),
]

def fetch(symbol):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(symbol,safe="") + "?range=7d&interval=1d"
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 StockVersity/2.0"})
    with urllib.request.urlopen(req,timeout=20) as r: obj=json.loads(r.read().decode())
    result=obj.get("chart",{}).get("result")
    if not result: raise ValueError("no chart result")
    item=result[0]; meta=item.get("meta",{}); quote=item.get("indicators",{}).get("quote",[{}])[0]
    raw_closes=quote.get("close") or []
    timestamps=item.get("timestamp") or []
    valid=[i for i,v in enumerate(raw_closes) if v is not None]
    if not valid: raise ValueError("daily close unavailable")
    last_i=valid[-1]
    price=meta.get("regularMarketPrice")
    if price is None: price=raw_closes[last_i]
    ts=meta.get("regularMarketTime")
    latest_bar_day=datetime.fromtimestamp(timestamps[last_i],IST).date() if last_i<len(timestamps) else None
    # During today's live session the latest completed close is yesterday's bar.
    # After today's close, use today's close as the comparison point's predecessor.
    if latest_bar_day == datetime.now(IST).date():
        prior=[i for i in valid if i<last_i]
        if not prior: raise ValueError("previous session close unavailable")
        prev=raw_closes[prior[-1]]
    else:
        prev=raw_closes[last_i]
    if not prev: raise ValueError("previous close unavailable")
    stamp=datetime.fromtimestamp(ts,IST).strftime("%d %b %H:%M") if ts else "time n/a"
    return float(price),(float(price)/float(prev)-1)*100,stamp

def get_font(size,bold=False):
    paths=([
      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
      "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"] if bold else [
      "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
      "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"])
    for p in paths:
        try:return ImageFont.truetype(p,size)
        except OSError:pass
    return ImageFont.load_default()

def main():
    now=datetime.now(IST)
    data={}
    for name,symbol in INDICES+SECTORS+GLOBAL:
        try:data[name]=fetch(symbol)
        except Exception:data[name]=None

    nifty=data.get("NIFTY 50")
    vix=data.get("INDIA VIX")
    sector_values=[(n,data.get(n)) for n,_ in SECTORS if data.get(n)]
    up=[x for x in sector_values if x[1][1]>0]
    down=[x for x in sector_values if x[1][1]<0]
    strongest=sorted(sector_values,key=lambda x:x[1][1],reverse=True)
    market_state="DATA INCOMPLETE"
    if nifty and len(sector_values)>=4:
        if nifty[1]>=0.35 and len(up)>len(down): market_state="POSITIVE / RISK-ON"
        elif nifty[1]<=-0.35 and len(down)>len(up): market_state="NEGATIVE / RISK-OFF"
        elif abs(nifty[1])<0.25: market_state="RANGE / SIDEWAYS"
        else: market_state="MIXED / SELECTIVE"

    W,H=1200,1900
    im=Image.new("RGB",(W,H),"#071827"); d=ImageDraw.Draw(im)
    white="#F4F8FC"; muted="#A9BDCE"; cyan="#42C8F5"; panel="#102B40"
    green="#35D39A"; red="#FF737A"; amber="#FFD27A"
    ftitle=get_font(52,True); fhead=get_font(29,True); fbody=get_font(24); fsmall=get_font(18); fbig=get_font(34,True)
    d.text((65,45),"STOCKVERSITY",font=ftitle,fill=white)
    d.text((68,112),"INDIAN MARKET | AFTER-MARKET REVIEW",font=fhead,fill=cyan)
    d.text((1135,58),now.strftime("%d %b %Y"),font=fbody,fill=muted,anchor="ra")
    d.text((1135,100),now.strftime("%H:%M IST"),font=fsmall,fill=muted,anchor="ra")
    d.line((65,165,1135,165),fill=cyan,width=3)

    # Market close
    d.text((68,195),"01  MARKET CLOSE",font=fhead,fill=cyan)
    for i,name in enumerate(["NIFTY 50","SENSEX","INDIA VIX"]):
        x=68+i*365; item=data.get(name)
        d.rounded_rectangle((x,245,x+335,385),radius=18,fill=panel,outline="#28506B",width=2)
        d.text((x+22,263),name,font=fsmall,fill=muted)
        if item:
            price,ch,stamp=item; col=green if ch>=0 else red
            d.text((x+22,300),f"{price:,.2f}",font=fbig,fill=white)
            d.text((x+22,348),f"{ch:+.2f}%  |  {stamp}",font=fsmall,fill=col)
        else:d.text((x+22,310),"DATA UNAVAILABLE",font=fbody,fill=amber)

    # Direction and evidence
    d.text((68,420),"02  SESSION CHARACTER",font=fhead,fill=cyan)
    state_color=green if "POSITIVE" in market_state else red if "NEGATIVE" in market_state else amber
    d.rounded_rectangle((68,470,1135,555),radius=16,fill=panel,outline=state_color,width=2)
    d.text((95,490),market_state,font=fbig,fill=state_color)
    d.text((95,535),f"Sector breadth proxy: {len(up)} positive | {len(down)} negative | {len(sector_values)} available",font=fsmall,fill=muted)

    # Sector table
    d.text((68,590),"03  SECTOR STRENGTH & DRAG",font=fhead,fill=cyan)
    d.text((95,640),"SECTOR",font=fsmall,fill=muted); d.text((750,640),"CHANGE",font=fsmall,fill=muted,anchor="ra"); d.text((1090,640),"READ",font=fsmall,fill=muted,anchor="ra")
    y=675
    for name,item in sorted(sector_values,key=lambda x:x[1][1],reverse=True):
        price,ch,stamp=item; col=green if ch>=0 else red
        d.line((90,y+42,1110,y+42),fill="#244258",width=1)
        d.text((95,y),name,font=fbody,fill=white)
        d.text((750,y),f"{ch:+.2f}%",font=fbody,fill=col,anchor="ra")
        d.text((1090,y),"LEADER" if ch==strongest[0][1][1] else ("DRAG" if ch==strongest[-1][1][1] else ""),font=fsmall,fill=col,anchor="ra")
        y+=48
    if not sector_values:
        d.text((95,y),"Sector data unavailable — no ranking inferred.",font=fbody,fill=amber); y+=48

    # Why it moved: evidence only
    y+=20; d.text((68,y),"04  WHAT THE DATA SUGGESTS",font=fhead,fill=cyan); y+=55
    bullets=[]
    if sector_values:
        leaders=", ".join(n for n,v in strongest[:2])
        laggards=", ".join(n for n,v in strongest[-2:])
        bullets.append(f"Relative strength: {leaders}.")
        bullets.append(f"Relative pressure: {laggards}.")
        if len(up)>len(down): bullets.append("More tracked sectors advanced than declined: breadth was supportive.")
        elif len(down)>len(up): bullets.append("More tracked sectors declined than advanced: breadth was weak.")
        else: bullets.append("Tracked sector breadth was balanced.")
    if nifty and vix:
        if nifty[1]<0 and vix[1]>0: bullets.append("Index weakness with rising India VIX points to higher risk aversion.")
        elif nifty[1]<0 and vix[1]<0: bullets.append("Index fell while India VIX eased: downside occurred without a volatility spike.")
        elif nifty[1]>0 and vix[1]<0: bullets.append("Index gain with easing India VIX is consistent with improving risk appetite.")
        else: bullets.append("Index and volatility signals are mixed; avoid over-reading one session.")
    if not bullets: bullets=["Insufficient verified data to explain the session."]
    for b in bullets:
        d.ellipse((82,y+9,96,y+23),fill=cyan); d.text((115,y),b,font=fbody,fill=white); y+=43

    # Global context strip
    y+=10; d.text((68,y),"05  GLOBAL CUES",font=fhead,fill=cyan); y+=48
    global_names=["S&P 500","NASDAQ","NIKKEI 225","HANG SENG","GOLD","BRENT","USD/INR","BITCOIN"]
    line=[]
    for n in global_names:
        it=data.get(n)
        if it: line.append(f"{n} {it[1]:+.2f}%")
    d.text((90,y),"  •  ".join(line)[:110],font=fsmall,fill=muted); y+=35
    d.text((90,y),"Cross-asset moves are context, not proof of the cause of Indian market moves.",font=fsmall,fill=amber)

    # Caution and source
    d.line((68,H-130,1135,H-130),fill="#28506B",width=2)
    d.text((68,H-105),"DATA NOTE",font=fsmall,fill=cyan)
    d.text((68,H-75),"Yahoo Finance daily chart feed; may be delayed. Sector indices are proxies.",font=fsmall,fill=muted)
    d.text((68,H-45),"No news catalyst is asserted without a verified source. Informational only.",font=fsmall,fill=muted)
    d.text((1135,H-45),"StockVersity",font=fhead,fill=cyan,anchor="ra")

    out=BytesIO(); im.save(out,format="JPEG",quality=91,optimize=True); out.seek(0)
    token=os.environ["TELEGRAM_BOT_TOKEN"]; chat=os.environ["TELEGRAM_CHAT_ID"]
    boundary="----StockVersityMarketReview"
    caption=f"StockVersity | After-market review | {now:%d %b %Y}\nNavy & electric-cyan edition. FII/DII cash report remains separate."
    parts=[]
    for k,v in [("chat_id",chat),("caption",caption)]:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"stockversity_after_market.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode()+out.read()+b"\r\n")
    body=b"".join(parts)+f"--{boundary}--\r\n".encode()
    req=urllib.request.Request(f"https://api.telegram.org/bot{token}/sendPhoto",data=body,headers={"Content-Type":f"multipart/form-data; boundary={boundary}"},method="POST")
    with urllib.request.urlopen(req,timeout=45) as r: result=json.loads(r.read().decode())
    if not result.get("ok"): raise RuntimeError("Telegram image delivery not confirmed")
    print("StockVersity after-market review image delivered.")

if __name__=="__main__": main()
