#!/usr/bin/env python3
"""StockVersity approved full-page after-market infographic (FII/DII excluded)."""
import json, os, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

IST=timezone(timedelta(hours=5,minutes=30))
INDICES=[("NIFTY 50","^NSEI"),("SENSEX","^BSESN"),("BANK NIFTY","^NSEBANK"),("INDIA VIX","^INDIAVIX")]
SECTORS=[("AUTO","^CNXAUTO"),("BANK","^NSEBANK"),("IT","^CNXIT"),("PHARMA","^CNXPHARMA"),("METAL","^CNXMETAL"),("FMCG","^CNXFMCG"),("REALTY","^CNXREALTY"),("ENERGY","^CNXENERGY"),("MEDIA","^CNXMEDIA"),("PSU BANK","^CNXPSUBANK"),("FIN SERVICE","^CNXFIN"),("CONSUMER DURABLES","^CNXCONSUMER")]
GLOBAL=[("S&P 500","^GSPC"),("NASDAQ","^IXIC"),("DOW","^DJI"),("NIKKEI 225","^N225"),("HANG SENG","^HSI"),("GOLD","GC=F"),("BRENT","BZ=F"),("USD/INR","INR=X"),("BITCOIN","BTC-USD")]

def quote(symbol):
    url="https://query1.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(symbol,safe="")+"?range=7d&interval=1d"
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 StockVersity/3.0"})
    with urllib.request.urlopen(req,timeout=20) as r: obj=json.loads(r.read().decode())
    item=obj["chart"]["result"][0]; meta=item["meta"]; vals=item["indicators"]["quote"][0]["close"]; ts=item.get("timestamp",[])
    valid=[i for i,v in enumerate(vals or []) if v is not None]
    if not valid: raise ValueError("no daily bars")
    i=valid[-1]; last=float(meta.get("regularMarketPrice") or vals[i])
    day=datetime.fromtimestamp(ts[i],IST).date() if i<len(ts) else None
    if day==datetime.now(IST).date():
        prev_i=[j for j in valid if j<i][-1]
        prev=float(vals[prev_i])
    else: prev=float(vals[i])
    if not prev: raise ValueError("no previous close")
    stamp=datetime.fromtimestamp(meta["regularMarketTime"],IST).strftime("%H:%M IST") if meta.get("regularMarketTime") else "daily close"
    return last,(last/prev-1)*100,stamp

def getfont(sz,bold=False):
    paths=["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    if not bold: paths.reverse()
    for p in paths:
        try:return ImageFont.truetype(p,sz)
        except OSError:pass
    return ImageFont.load_default()

def news_items():
    # Headlines are included only when the public RSS feed returns parseable items.
    url="https://news.google.com/rss/search?q=India+stock+market+Nifty+Sensex+close&hl=en-IN&gl=IN&ceid=IN:en"
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req,timeout=12) as r: root=ET.fromstring(r.read())
        out=[]
        for it in root.findall(".//item")[:4]:
            title=(it.findtext("title") or "").strip()
            if title: out.append(title)
        return out
    except Exception:return []

def main():
    now=datetime.now(IST); data={}
    for n,s in INDICES+SECTORS+GLOBAL:
        try:data[n]=quote(s)
        except Exception:data[n]=None
    valid_sec=[(n,v) for n,_ in SECTORS if (v:=data.get(n)) is not None]
    gain=sorted([x for x in valid_sec if x[1][1]>0],key=lambda x:x[1][1],reverse=True)
    loss=sorted([x for x in valid_sec if x[1][1]<0],key=lambda x:x[1][1])
    adv=len(gain); dec=len(loss); unch=len(valid_sec)-adv-dec
    nifty=data.get("NIFTY 50"); vix=data.get("INDIA VIX")
    if nifty and valid_sec:
        if nifty[1]>=.25 and adv>dec: mood="BULLISH / POSITIVE"
        elif nifty[1]<=-.25 and dec>adv: mood="BEARISH / NEGATIVE"
        elif abs(nifty[1])<.25: mood="SIDEWAYS / RANGE-BOUND"
        else:mood="MIXED / SELECTIVE"
    else:mood="DATA INSUFFICIENT"
    moodcol="#2CCB87" if "BULL" in mood else "#FF6873" if "BEAR" in mood else "#FFD166"

    W,H=1500,2200
    im=Image.new("RGB",(W,H),"#071B31"); d=ImageDraw.Draw(im)
    white="#F6F8FC"; cyan="#42C8F5"; muted="#B9C8D8"; panel="#102D4A"; line="#28516E"; green="#32D296"; red="#FF6D78"; yellow="#FFD166"
    title=getfont(64,True); head=getfont(34,True); sub=getfont(25,True); body=getfont(25); small=getfont(19); big=getfont(39,True)
    def box(x,y,w,h,fill=panel,outline=line,r=20):
        d.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=fill,outline=outline,width=2)
    def section(y,num,label):
        d.text((65,y),num,font=head,fill=yellow); d.text((125,y),label,font=head,fill=cyan)
    # branded masthead
    d.text((65,35),"YOUR",font=title,fill=white)
    d.text((250,35),"AFTER-MARKET EDGE",font=title,fill=yellow)
    d.text((68,112),"INDIA MARKET CLOSE  •  "+now.strftime("%A, %d %B %Y").upper(),font=sub,fill=cyan)
    d.text((1430,54),"STOCKVERSITY",font=head,fill=white,anchor="ra")
    d.text((1430,100),"MARKET INTELLIGENCE",font=small,fill=muted,anchor="ra")
    d.line((65,165,1435,165),fill=cyan,width=4)

    # Index tiles
    section(195,"01","INDIAN MARKET CLOSE")
    names=[x[0] for x in INDICES]
    for i,n in enumerate(names):
        x=65+i*350; box(x,250,325,150)
        v=data.get(n); d.text((x+22,268),n,font=sub,fill=muted)
        if v:
            p,ch,tm=v; col=green if ch>=0 else red
            d.text((x+22,305),f"{p:,.2f}",font=big,fill=white)
            d.text((x+22,360),f"{ch:+.2f}%  |  {tm}",font=small,fill=col)
        else:d.text((x+22,325),"QUOTE UNAVAILABLE",font=body,fill=yellow)

    # breadth and mood
    section(430,"02","MARKET BREADTH & MOOD")
    box(65,485,660,205); box(750,485,685,205)
    d.text((92,505),"SECTOR BREADTH PROXY",font=sub,fill=muted)
    d.text((100,558),f"{adv}",font=big,fill=green); d.text((100,615),"ADVANCING",font=small,fill=muted)
    d.text((310,558),f"{dec}",font=big,fill=red); d.text((310,615),"DECLINING",font=small,fill=muted)
    d.text((525,558),f"{unch}",font=big,fill=yellow); d.text((525,615),"UNCHANGED",font=small,fill=muted)
    d.text((780,505),"MARKET MOOD",font=sub,fill=muted)
    d.text((780,560),mood,font=head,fill=moodcol)
    d.text((780,615),f"Based on index move + {len(valid_sec)} tracked sector indices",font=small,fill=muted)

    # sector leader and laggard
    section(720,"03","SECTOR PERFORMANCE — LEADERS & LAGGARDS")
    box(65,775,660,410); box(750,775,685,410)
    d.text((95,795),"TOP GAINERS",font=head,fill=green); d.text((780,795),"TOP LAGGARDS",font=head,fill=red)
    for idx,(n,v) in enumerate(gain[:6]):
        y=850+idx*52; d.text((100,y),n,font=body,fill=white); d.text((680,y),f"+{v[1]:.2f}%",font=body,fill=green,anchor="ra")
    for idx,(n,v) in enumerate(loss[:6]):
        y=850+idx*52; d.text((785,y),n,font=body,fill=white); d.text((1390,y),f"{v[1]:.2f}%",font=body,fill=red,anchor="ra")
    if not gain:d.text((100,860),"No verified positive sector quotes",font=body,fill=yellow)
    if not loss:d.text((785,860),"No verified negative sector quotes",font=body,fill=yellow)

    # explanatory read-through
    section(1215,"04","WHY THE MARKET MOVED — DATA-LED READ")
    box(65,1270,1370,250)
    bullets=[]
    if nifty:
        if nifty[1]<0:bullets.append(f"NIFTY closed lower ({nifty[1]:+.2f}%); the session bias was negative.")
        elif nifty[1]>0:bullets.append(f"NIFTY closed higher ({nifty[1]:+.2f}%); the session bias was positive.")
        else:bullets.append("NIFTY was nearly unchanged; the session was range-bound.")
    if gain and loss:bullets.append(f"Relative support came from {', '.join(n for n,v in gain[:2])}; pressure came from {', '.join(n for n,v in loss[:2])}.")
    if dec>adv:bullets.append(f"Sector breadth was weak: {dec} tracked groups declined versus {adv} advancing.")
    elif adv>dec:bullets.append(f"Sector breadth was supportive: {adv} tracked groups advanced versus {dec} declining.")
    if nifty and vix:
        if nifty[1]<0 and vix[1]<0:bullets.append("India VIX also eased; the decline did not coincide with a volatility spike.")
        elif nifty[1]<0 and vix[1]>0:bullets.append("India VIX rose with the index decline, consistent with increased hedging demand.")
        elif nifty[1]>0 and vix[1]<0:bullets.append("Index gains with easing VIX point to improving near-term risk appetite.")
    if not bullets:bullets=["Insufficient verified index/sector data to explain the session."]
    for i,t in enumerate(bullets[:4]):
        y=1300+i*48; d.ellipse((95,y+9,111,y+25),fill=cyan); d.text((130,y),t,font=body,fill=white)

    # headline context panel
    section(1550,"05","MARKET NEWS & CATALYST CHECK")
    box(65,1605,1370,260)
    headlines=news_items()
    if headlines:
        for i,t in enumerate(headlines[:4]):
            y=1630+i*48
            d.ellipse((95,y+9,110,y+24),fill=yellow)
            # keep each headline within the poster width
            d.text((130,y),t[:92],font=small,fill=white)
    else:
        d.text((100,1650),"NEWS FEED UNAVAILABLE — no catalyst has been asserted.",font=body,fill=yellow)
        d.text((100,1705),"The market explanation above is based only on observed index, sector and volatility data.",font=small,fill=muted)

    # global cues
    section(1895,"06","GLOBAL & COMMODITY CUES")
    box(65,1950,1370,125)
    cues=[]
    for n,_ in GLOBAL:
        v=data.get(n)
        if v:cues.append(f"{n} {v[1]:+.2f}%")
    d.text((95,1980),"  •  ".join(cues)[:130],font=small,fill=white)
    d.text((95,2025),"Context only; global moves are not proof of the cause of Indian market moves.",font=small,fill=yellow)
    d.line((65,2100,1435,2100),fill=line,width=2)
    d.text((65,2120),"Sources: Yahoo Finance chart feed + Google News RSS headlines. Quotes may be delayed; verify with broker.",font=small,fill=muted)
    d.text((1435,2160),"StockVersity  ♥",font=head,fill=cyan,anchor="ra")
    d.text((65,2160),"Informational only. No FII/DII cash figures or next-session forecast in this report.",font=small,fill=muted)

    out=BytesIO(); im.save(out,format="JPEG",quality=93,optimize=True); out.seek(0)
    token=os.environ["TELEGRAM_BOT_TOKEN"]; chat=os.environ["TELEGRAM_CHAT_ID"]; boundary="----StockVersityAfterMarketEdge"
    caption=f"📊 YOUR AFTER-MARKET EDGE | {now:%A, %d %B %Y}\nApproved full-page infographic layout. FII/DII cash flow remains a separate handwritten report."
    parts=[]
    for k,v in [("chat_id",chat),("caption",caption)]:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"StockVersity_After_Market_Edge.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode()+out.read()+b"\r\n")
    body=b"".join(parts)+f"--{boundary}--\r\n".encode()
    req=urllib.request.Request(f"https://api.telegram.org/bot{token}/sendPhoto",data=body,headers={"Content-Type":f"multipart/form-data; boundary={boundary}"},method="POST")
    with urllib.request.urlopen(req,timeout=50) as r: result=json.loads(r.read().decode())
    if not result.get("ok"):raise RuntimeError("Telegram did not confirm photo delivery")
    print("StockVersity approved after-market infographic delivered.")

if __name__=="__main__":main()
