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


def draw_activity(image, message, frame, position, width):
    height = 12
    ink = "#e7dcba"
    screen = Image.new("RGB", (width, height), "#28263c")
    draw = ImageDraw.Draw(screen)
    typeface = font(8)
    message_width = ceil(draw.textlength(message, font=typeface))
    # Hold the first words briefly and let the end finish scrolling into view.
    offset = max(0, message_width - width) * max(0, min(frame - 5, 22)) // 22
    draw.text((-offset, 1), message, font=typeface, fill=ink, anchor="lt")
    image.paste(screen, position)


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
    image = Image.new("RGB", (W, H), "#1b141f")
    draw = ImageDraw.Draw(image)

    def rect(box, color):
        draw.rectangle(box, fill=color)

    def poly(points, color):
        draw.polygon(points, fill=color)

    def text(position, label, color="#ffe4c5", size=8, bold=False, anchor="lt"):
        draw.text(position, label, font=font(size, bold), fill=color, anchor=anchor)

    def line(points, color, width=1):
        draw.line(points, fill=color, width=width)

    # Framed loft with warm wood and a rose-colored wall.
    rect((4, 4, 475, 265), "#673c4c")
    rect((6, 6, 473, 263), "#231923")
    rect((10, 33, 469, 198), "#543348")
    for y in range(37, 197, 16):
        line((11, y, 468, y), "#623b50")
        for x in range(21 + (y % 32) * 2, 467, 44):
            line((x, y, x, y + 15), "#5d394e")
    rect((10, 191, 469, 198), "#352333")
    rect((10, 199, 469, 239), "#815046")
    for y in (207, 219, 233):
        line((10, y, 469, y), "#5d3940")
    for x in range(30, 468, 38):
        line((x, 239, 235 + (x - 235) * 3 // 4, 199), "#704348")
    rect((10, 10, 469, 31), "#352434")
    rect((18, 17, 24, 23), "#ed9e73")
    text((32, 15), "DEVELOPER ROOM", size=11, bold=True)
    text((461, 16), "DHRUMIL THAKAR", "#efb8a4", 10, True, "rt")

    # A wide city window with a changing sky and foreground weather.
    condition = weather_condition(data["code"])
    day = data["day"]
    rect((20, 48, 225, 163), "#302235")
    rect((25, 52, 220, 157), "#ad695e")
    sky_colors = ("#52648d", "#827fac", "#bb8baa", "#e7a58e") if day else (
        "#242842", "#303555", "#424066", "#665172"
    )
    for y, color in zip((57, 78, 99, 120), sky_colors):
        rect((30, y, 215, y + 20), color)
    rect((30, 141, 215, 151), sky_colors[-1])
    if condition == "Clear":
        if day:
            draw.ellipse((174, 66, 190, 82), fill="#ffd7a1")
        else:
            draw.ellipse((176, 64, 190, 78), fill="#ffe0b8")
            draw.ellipse((181, 62, 192, 74), fill=sky_colors[0])
            for x, y in ((44, 69), (82, 75), (112, 64), (148, 72), (206, 65)):
                rect((x, y, x + 1, y + 1), "#c5bdda")
    else:
        cloud = "#c3a0b6" if day else "#68607f"
        drift = (0, 1, 2, 3, 2, 1)[(i // 4) % 6]
        for x, y in ((39, 69), (103, 82), (174, 72)):
            x += drift
            rect((x, y + 4, x + 27, y + 7), cloud)
            rect((x + 5, y, x + 18, y + 5), cloud)

    poly(((30, 123), (64, 107), (96, 120), (140, 100), (181, 120), (215, 110),
          (215, 151), (30, 151)), "#665b80")
    buildings = ((30, 121, 16), (48, 110, 19), (71, 127, 15), (89, 112, 17),
                 (109, 122, 13), (126, 106, 23), (153, 125, 14), (171, 116, 20),
                 (195, 106, 20))
    for index, (x, y, width) in enumerate(buildings):
        rect((x, y, x + width - 1, 151), ("#423b59", "#514460")[index % 2])
        rect((x + 3, y - 3, x + width - 4, y), "#564863")
        for wx in range(x + 3, x + width - 4, 6):
            for wy in range(y + 7, 149, 7):
                if (wx + wy + index) % 5 < 3:
                    rect((wx, wy, wx + 2, wy + 2), "#d4a580" if day else "#f5be83")
    if condition in ("Rain", "Storm", "Snow"):
        for index, x in enumerate(range(34, 214, 9)):
            y = 61 + (index * 17 + i * 3) % 81
            if condition == "Snow":
                rect((x, y, x + 1, y + 1), "#ebf1ea")
            else:
                line((x, y, x - 3, y + 5), "#b6bfd5")
    if condition == "Fog":
        for x, y in ((38, 96), (124, 102), (68, 122), (142, 132)):
            rect((x, y, x + 57, y + 2), "#a294b1")
    rect((120, 54, 125, 155), "#ad695e")
    rect((28, 97, 216, 100), "#ad695e")
    rect((17, 155, 228, 163), "#cc856c")
    rect((17, 163, 228, 166), "#483044")
    text((21, 37), CONFIG.get("city", "").upper()[:24], "#ffe4c5", 8, True)
    weather = " | ".join(part for part in (data["weather"], condition) if part)
    text((225, 37), weather, "#ffe4c5", 8, True, "rt")

    # Books, support brackets, and a hanging plant.
    rect((270, 93, 449, 100), "#ba795f")
    rect((274, 101, 445, 105), "#342437")
    for x in (279, 437):
        poly(((x, 100), (x + 7, 100), (x, 111)), "#955b52")
    book_colors = ("#c4777a", "#749e9e", "#b99964", "#9382ad", "#7f9f77")
    book_labels = {"JAVASCRIPT": "JS", "TYPESCRIPT": "TS", "PYTHON": "PY", "KOTLIN": "KT"}
    for index, name in enumerate(data["books"][:5]):
        x = 280 + index * 24
        top = (67, 59, 64, 70, 62)[index]
        rect((x, top, x + 18, 92), book_colors[index])
        rect((x + 2, top + 2, x + 16, top + 4), "#f3cfa8")
        text((x + 9, 79), book_labels.get(name, name[:4]), "#231923", 7, True, "mt")
    text((270, 46), "REPOSITORY LANGUAGES", "#efb8a4", 8, True)
    poly(((409, 78), (434, 78), (431, 92), (412, 92)), "#c78770")
    for points in (((421, 78), (417, 65), (407, 61), (412, 72)),
                   ((422, 78), (426, 62), (437, 58), (433, 70)),
                   ((427, 75), (441, 69), (447, 72), (435, 78))):
        poly(points, "#91aa83")

    # Desk, lit monitor, task lamp, and a steaming coffee mug.
    rect((243, 183, 453, 191), "#d99a74")
    rect((243, 191, 453, 196), "#a46051")
    for x in (249, 440):
        rect((x, 196, x + 5, 231), "#502f3d")
    poly(((410, 147), (437, 147), (455, 182), (390, 182)), "#79504f")
    rect((422, 147, 425, 178), "#8f6a63")
    rect((413, 179, 435, 182), "#b48772")
    poly(((409, 146), (416, 133), (430, 133), (438, 146)), "#e1aa7f")
    rect((409, 146, 438, 149), "#ffcd98")
    rect((259, 115, 402, 169), "#302538")
    rect((262, 118, 399, 167), "#93757f")
    rect((265, 121, 396, 164), "#28263c")
    rect((265, 121, 396, 133), "#3e3a57")
    text((270, 124), "RECENT GITHUB COMMITS", "#b7ded8", 8, True)
    update, frame = divmod(i, FRAMES_PER_UPDATE)
    message = data["activity"][update % len(data["activity"])]
    draw_activity(image, message, frame, (270, 138), 121)
    text((270, 153), ">", "#c4e4d7", bold=True)
    if i % 8 < 5:
        rect((280, 154, 285, 160), "#b7ded8")
    rect((322, 170, 336, 178), "#93757f")
    rect((306, 179, 353, 182), "#302538")
    rect((265, 178, 299, 182), "#3f3448")
    for x in range(268, 298, 4):
        rect((x, 179, x + 2, 179), "#d3b8a6")
    rect((375, 173, 385, 182), "#719a98")
    line((386, 175, 389, 175, 389, 179, 386, 179), "#97c5b7")
    if i % 8 < 6:
        line((378, 171, 377 + i % 3, 168, 380 + i % 3, 166), "#d7b7ae")

    # Woven rug and a curled-up ginger cat in the foreground.
    poly(((51, 193), (191, 193), (223, 230), (24, 230)), "#a26375")
    poly(((59, 196), (184, 196), (209, 225), (38, 225)), "#6b4058")
    for x in range(49, 206, 10):
        line((x, 226, x - 2, 230), "#e2a187")
    draw.ellipse((90, 200, 165, 220), fill="#4e3349")
    breath = (i // 4) % 2
    draw.ellipse((92, 193 - breath, 146, 216), fill="#d99768")
    draw.ellipse((103, 198 - breath, 143, 213), fill="#efb282")
    rect((132, 196, 155, 211), "#dfa371")
    poly(((131, 199), (132, 190), (141, 198)), "#dfa371")
    poly(((148, 198), (154, 190), (155, 200)), "#dfa371")
    line((137, 203, 141, 204, 143, 203), "#693f43")
    line((148, 203, 151, 204, 153, 203), "#693f43")
    rect((145, 206, 147, 207), "#93575a")
    line((99, 206, 98, 211, 110, 215, 123, 214), "#b46e59", 3)
    if i % 8 < 6:
        text((159 + i % 4, 193 - i % 4 * 2), "z", "#ffe4c5", 8, True)

    rect((10, 243, 469, 259), "#352434")
    text((18, 247), "C# / .NET / POSTGRESQL", "#b7ded8", 8, True)
    text((461, 247), data["stamp"], "#efb8a4", 8, anchor="rt")
    return image.resize((960, 540), Image.Resampling.NEAREST)


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--offline",action="store_true");parser.add_argument("--output",type=Path,default=ROOT/"assets"/"developer-loft.gif");args=parser.parse_args()
    data=get_data(args.offline)
    frames=[render(data,i) for i in range(len(data["activity"]) * FRAMES_PER_UPDATE)]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    frames[0].save(args.output,save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True,disposal=2)
    if args.offline: frames[0].save(args.output.with_suffix(".png"))
    print(f"Rendered {len(frames)} frames to {args.output}")
if __name__=="__main__": main()
