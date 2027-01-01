"""Original pixel room: generated image, with public GitHub & optional city weather."""
import argparse, json, urllib.request, urllib.parse
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
from math import ceil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "room.json").read_text())
W,H=480,270
FRAMES_PER_UPDATE = 32
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
@lru_cache(maxsize=None)
def font(s,b=False):
    for name in (BOLD if b else FONT, "consolab.ttf" if b else "consola.ttf"):
        try:
            return ImageFont.truetype(name, s)
        except OSError:
            continue
    return ImageFont.load_default(size=s)


def weather_condition(code):
    if code in (0, 1):
        return "Clear"
    if code in (2, 3):
        return "Cloudy"
    if code in (45, 48):
        return "Fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "Snow"
    if code in (95, 96, 99):
        return "Storm"
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        return "Rain"
    return ""


def draw_activity(image, message, frame):
    width, height = 101, 12
    ink = "#e7dcba"
    screen = Image.new("RGB", (width, height), "#101d26")
    draw = ImageDraw.Draw(screen)
    typeface = font(8)
    message_width = ceil(draw.textlength(message, font=typeface))
    # Hold the first words briefly and let the end finish scrolling into view.
    offset = max(0, message_width - width) * max(0, min(frame - 5, 22)) // 22
    draw.text((-offset, 1), message, font=typeface, fill=ink, anchor="lt")
    image.paste(screen, (198, 136))


def fetch(url):
    headers={"User-Agent":"Dev-Room-Generator","Accept":"application/json"}
    if url.startswith("https://api.github.com/"): headers["Accept"]="application/vnd.github+json"
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=15) as r:
        return json.load(r)
def get_data(offline):
    data={"weather":"Not updated","code":None,"day":1,
          "books":["C#","SQL","JAVA","KOTLIN","PYTHON"],
          "activity":["Public updates appear here","when the workflow runs."],"stamp":"PREVIEW / OFFLINE"}
    if offline:
        if CONFIG.get("weather_enabled"):
            data.update(weather="24°C", code=2)
        else:
            data["weather"] = "Weather off"
        return data
    user=urllib.parse.quote(CONFIG["username"],safe="")
    try:
        repos=fetch(f"https://api.github.com/users/{user}/repos?sort=pushed&per_page=100&type=owner")
        counts=Counter(r["language"] for r in repos if r.get("language") and not r.get("fork"))
        if counts: data["books"]=[name.upper() for name,_ in counts.most_common(5)]
    except Exception as exc: print("Languages unavailable:",type(exc).__name__)
    try:
        events=fetch(f"https://api.github.com/users/{user}/events/public?per_page=50")
        hits=[]
        for e in events:
            if e.get("type")!="PushEvent": continue
            repo=e.get("repo",{}).get("name","")
            if not repo or repo.lower()==f"{CONFIG['username']}/{CONFIG['username']}".lower(): continue
            sha=e.get("payload",{}).get("head")
            if not sha: continue
            try:
                path="/".join(urllib.parse.quote(p,safe="") for p in repo.split("/"))
                details=fetch(f"https://api.github.com/repos/{path}/commits/{urllib.parse.quote(sha,safe='')}")
                title=details["commit"]["message"].splitlines()[0]
            except Exception: title="Public push"
            hits.append((repo.split("/")[-1], title))
            if len(hits)==5: break
        data["activity"]=[f"{r}: {m}" for r,m in hits] or ["No recent public pushes","Private work stays private."]
    except Exception as exc:
        print("Activity unavailable:",type(exc).__name__)
        data["activity"]=["GitHub activity unavailable","Will retry next refresh."]
    if CONFIG.get("weather_enabled"):
        try:
            args=urllib.parse.urlencode({"latitude":CONFIG["latitude"],"longitude":CONFIG["longitude"],
                 "current":"temperature_2m,weather_code,is_day","timezone":"auto"})
            cur=fetch("https://api.open-meteo.com/v1/forecast?"+args)["current"]
            data.update(weather=f"{round(cur['temperature_2m'])}°C",code=cur["weather_code"],day=cur["is_day"])
        except Exception as exc: print("Weather unavailable:",type(exc).__name__)
    else: data["weather"]="Weather off"
    data["stamp"]=datetime.now(timezone.utc).strftime("%d %b %H:%M UTC").upper()
    return data

def render(data, i):
    im=Image.new("RGB",(W,H),"#111820"); d=ImageDraw.Draw(im)
    def r(x,y,x2,y2,c): d.rectangle((x,y,x2,y2),fill=c)
    def p(points,c): d.polygon(points,fill=c)
    def t(x,y,s,c="#d8e3df",size=8,b=False): d.text((x,y),s,font=font(size,b),fill=c,anchor="lt")
    def line(x,y,x2,y2,c,w=1): d.line((x,y,x2,y2),fill=c,width=w)
    # Outer panel & wall
    r(3,3,476,266,"#263a42"); r(5,5,474,264,"#101820")
    r(10,10,469,37,"#16242d"); t(19,19,"DEVELOPER ROOM","#8ec8bc",11,True)
    t(352,19,"DHRUMIL THAKAR","#e2efe6",11,True)
    r(10,40,469,212,"#26343c")
    for x in range(10,469,24): line(x,40,x,212,"#2a3a41")
    r(10,204,469,213,"#15222a"); r(10,214,469,245,"#36403e")
    for y in (219,229,240): line(10,y,469,y,"#293430")
    for x in range(10,432,43): line(x,245,x+38,214,"#293430")
    # Window frame
    r(28,55,163,136,"#101b23"); r(32,59,159,132,"#685944"); r(36,63,155,128,"#91b2b5" if data["day"] else "#23354c")
    condition = weather_condition(data["code"])
    sky="#9ebdba" if data["day"] else "#212e48"; r(38,65,153,126,sky)
    if condition == "Clear" and data["day"]:
        r(128,71,140,83,"#efd095"); r(125,74,143,80,"#efd095")
    elif condition == "Clear":
        r(130,71,140,81,"#e3deb4"); r(135,69,142,77,sky)
        for x,y in ((44,70),(57,83),(77,73),(113,77),(149,86)):
            r(x,y,x+1,y+1,"#a4b1c7")
    else:
        cloud = "#d0ded4" if data["day"] else "#5d7088"
        for x,y in [(48,74),(92,80),(126,72)]:
            x += (0, 1, 2, 1)[(i // 4) % 4]
            r(x,y+4,x+19,y+8,cloud); r(x+5,y,x+13,y+6,cloud)
    p([(38,116),(62,94),(82,110),(111,87),(153,109),(153,126),(38,126)],"#387372" if data["day"] else "#384c66")
    p([(38,122),(72,105),(96,120),(123,103),(153,116),(153,126),(38,126)],"#315c60")
    for x,y in [(48,92),(79,98),(133,99)]:
        r(x,y,x+9,126,"#56696c"); r(x+3,y+4,x+5,y+6,"#edce91")
    if condition in ("Rain", "Storm"):
        for x in range(40,153,12): line(x+(i%3),71+(x%30),x-3+(i%3),77+(x%30),"#a8cad2")
    elif condition == "Snow":
        for x in range(42,151,13):
            y = 68 + (x * 7 + i * 2) % 54
            r(x+(i%3),y,x+1+(i%3),y+1,"#ebf1ea")
    elif condition == "Fog":
        for x,y in ((40,87),(107,88),(48,107),(85,117)):
            r(x,y,x+41,y+2,"#9aadae")
    r(94,63,97,128,"#685944"); r(36,94,155,97,"#685944"); r(25,133,166,139,"#9b7a57")
    r(29,41,163,53,"#16242d"); t(34,43,CONFIG["city"].upper()[:10],"#b1c2b9",8,True)
    t(86,43,data["weather"],"#e7c98c",8,True)
    if condition:
        t(94,142,condition.upper(),"#c1d0cc",7,True)
    # Book shelf
    r(300,53,451,106,"#17252b"); r(304,57,447,102,"#34403e"); r(299,103,453,109,"#86664a"); r(303,109,449,112,"#18242b")
    palette=["#936ca4","#387a8b","#c59162","#6d9a79","#a95e65"]
    for j,name in enumerate(data["books"][:5]):
        x=311+j*25; h=[36,42,34,38,30][j]
        r(x,102-h,x+20,102,palette[j]);r(x+2,104-h,x+18,106-h,"#e9d8b2")
        r(x+2,94,x+18,96,"#b7aca0")
        short={"JAVASCRIPT":"JS","TYPESCRIPT":"TS","PYTHON":"PY","C#":"C#","KOTLIN":"KT","JAVA":"JAVA","HTML":"HTML","CSS":"CSS","SQL":"SQL","C++":"C++"}.get(name,name[:4])
        t(x+2,82,short,"#f2ede1",7,True)
    t(302,44,"LANGUAGE SHELF","#9fb4aa",7,True)
    # wall poster
    r(174,53,284,98,"#102029"); r(178,57,280,94,"#34534f")
    t(197,63,"QUERY PLAN","#d8e7d1",9,True)
    t(190,78,"EXPLAIN ANALYZE","#b2c7b4",8,True)
    # desk board and computer
    r(164,182,441,191,"#ad8058"); r(164,191,441,196,"#684a36")
    r(174,196,181,233,"#594538"); r(424,196,431,233,"#594538")
    r(186,113,309,169,"#111b23"); r(190,117,305,165,"#617977"); r(193,120,302,162,"#101d26")
    t(199,125,"RECENT PUBLIC WORK","#87c2af",7,True)
    update, frame = divmod(i, FRAMES_PER_UPDATE)
    msg = data["activity"][update % len(data["activity"])]
    draw_activity(im, msg, frame)
    t(199,150,">$","#81c5a5",8,True)
    if i%4<2: r(213,151,218,157,"#81c5a5")
    r(239,169,255,178,"#647b79"); r(224,178,270,181,"#101b23")
    # keyboard
    r(192,178,220,181,"#595f60")
    for x in range(194,217,4): r(x,179,x+2,179,"#bec1b2")
    # secondary monitor backend schematic
    r(316,127,399,172,"#121b23"); r(319,130,396,169,"#5f7775"); r(322,133,393,166,"#172a32")
    t(327,137,"REST API","#b2dfd0",8,True)
    t(327,149,"C#  >  SQL","#b7c1c4",7)
    r(330,160,386,162,"#34534f");r(330,160,330+(i%8)*7,162,"#96c6a8")
    r(352,172,362,178,"#667a75");r(344,178,370,181,"#132129")
    # lamp
    r(412,174,427,181,"#57615e"); r(418,142,421,175,"#596f70")
    p([(408,142),(415,128),(425,128),(433,142)],"#c4a573")
    r(409,142,432,144,"#e0c28c")
    r(401,171,410,180,"#a55960"); r(411,173,413,177,"#ce8182")
    if i % 8 < 6:
        line(404+i%2,169,406+i%2,166-i%3,"#849a96")
    # server tower
    r(406,199,423,230,"#101b23");r(409,201,420,227,"#455b60")
    for y in (206,213,220): r(411,y,417,y+2,"#75d3ab" if i%3 else "#d7b47b")
    # plant on cabinet
    r(35,183,153,193,"#8a674e");r(38,193,150,231,"#594637")
    r(45,200,143,211,"#73543e");r(45,217,143,226,"#73543e")
    r(89,203,97,205,"#bdab89");r(89,220,97,222,"#bdab89")
    r(42,170,62,182,"#b07c61");r(39,168,65,172,"#d59e78")
    line(52,168,52,150,"#78a18b",2)
    p([(52,160),(37,151),(36,145),(49,149)],"#649578")
    p([(52,155),(65,142),(71,143),(67,151)],"#82ae88")
    # cat curled up on sideboard
    r(87,169,139,182,"#bd8456");r(95,164,128,177,"#d39b67")
    r(119,157,138,171,"#d39b67");r(119,154,123,162,"#d39b67");r(134,153,138,161,"#d39b67")
    r(123,163,131,164,"#6f4e3b");r(135,166,138,167,"#654b41")
    r(81,174,98,178,"#cb905b");r(79,171,83,176,"#cb905b")
    if i%6<4: t(139+(i%3),151-(i%3)*3,"z","#adbfbb",9,True)
    # footnote
    r(10,246,469,260,"#18252d");t(18,250,"C# / POSTGRESQL / APIs","#9bc5b9",7,True)
    t(204,250,"UPDATED: "+data["stamp"],"#a1b2aa",7)
    return im.resize((960,540),Image.Resampling.NEAREST)

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--offline",action="store_true");parser.add_argument("--output",type=Path,default=ROOT/"assets"/"dev-room.gif");args=parser.parse_args()
    data=get_data(args.offline)
    frames=[render(data,i) for i in range(len(data["activity"]) * FRAMES_PER_UPDATE)]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    frames[0].save(args.output,save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True,disposal=2)
    if args.offline: frames[0].save(args.output.with_suffix(".png"))
    print(f"Rendered {len(frames)} frames to {args.output}")
if __name__=="__main__": main()
