"""سعراتي · Sa'rati — AI calorie & nutrition tracker (Streamlit)."""
import html
import json
import os
import re
import sqlite3
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import plotly.graph_objects as go
import streamlit as st

DB_PATH = os.environ.get("SARATI_DB", "sarati.db")
MODEL = os.environ.get("SARATI_MODEL", "claude-sonnet-5-5")
TZ = ZoneInfo("Asia/Riyadh")  # Saudi Arabia default
SLOTS = ["breakfast", "lunch", "dinner", "snack"]
COL = {"kcal": "#ff375f", "p": "#5e5ce6", "c": "#ff9f0a", "f": "#2bb5c9"}
ACT = {"sedentary": 1.2, "light": 1.375, "moderate": 1.55, "active": 1.725, "athlete": 1.9}

TXT = {
    "ar": dict(
        home="الرئيسية", logger="مسجّل الطعام", history="السجل", profile="حسابي",
        breakfast="الفطور", lunch="الغداء", dinner="العشاء", snack="وجبات خفيفة",
        kcal="سعرة", cal="السعرات", protein="البروتين", carbs="الكربوهيدرات", fat="الدهون", g="غ",
        eaten="المتناول", target="الهدف", remaining="المتبقي", left="متبقي", over="تجاوزت",
        today="اليوم", yesterday="أمس", journal="يوميات الطعام", macros="العناصر الغذائية",
        nothing="لا يوجد شيء مسجّل", est="القيم الغذائية تقديرية من الذكاء الاصطناعي وليست دقيقة 100٪، ويمكنك تعديلها.",
        ai_est="تقدير AI", manual="يدوي", edited="معدّل",
        welcome="ماذا أكلت اليوم؟", welcome_p="اكتب وجبتك بالعربية أو الإنجليزية وسأحلّلها.",
        ph="اكتب ما أكلته أو اسألني…", q=["كم باقي لي؟", "كم بروتين أكلت؟", "اقترح وجبة", "ملخص اليوم"],
        qm=["كم سعرة باقية لي اليوم؟", "كم بروتين تناولت اليوم؟", "اقترح لي وجبة مناسبة للماكروز المتبقية اليوم", "أعطني ملخصاً لتغذيتي اليوم"],
        analysis="تحليل تقديري", conf=dict(high="ثقة عالية", medium="ثقة متوسطة", low="ثقة منخفضة"),
        meal_total="مجموع الوجبة", add="أضف إلى سجل اليوم", dismiss="تجاهل", added="تمت الإضافة إلى السجل", dismissed="تم التجاهل",
        grams="الكمية (غرام)", include="إدراج", slot="الوجبة", name="الاسم", save="حفظ", delete="حذف", add_manual="إضافة يدوية",
        added_msg="أُضيفت إلى {s}. متبقي لك {r} سعرة اليوم.", over_msg="أُضيفت إلى {s}. تجاوزت هدفك بـ {r} سعرة.",
        no_key="مفتاح Anthropic API غير مضبوط (ANTHROPIC_API_KEY). يمكنك الإضافة يدوياً.", ai_fail="تعذّر التحليل الآن. حاول مرة أخرى.",
        nofood="لم أجد طعاماً في رسالتك.", last7="آخر 7 أيام", avg="المتوسط اليومي", pick_day="اختر اليوم", day_total="إجمالي اليوم",
        recent="الأيام السابقة", no_data="لا توجد سجلات بعد",
        personal="المعلومات الشخصية", age="العمر", weight="الوزن (كجم)", height="الطول (سم)", gender="الجنس", male="ذكر", female="أنثى",
        activity="مستوى النشاط", goal="الهدف",
        act=dict(sedentary="خامل", light="نشاط خفيف (1–3 أيام)", moderate="نشاط متوسط (3–5 أيام)", active="نشاط عالٍ (6–7 أيام)", athlete="رياضي / عمل بدني شاق"),
        goals=dict(loss="خسارة الدهون", maintain="الحفاظ على الوزن", muscle="بناء العضلات"),
        targets="أهدافك اليومية", auto_t="محسوبة تلقائياً (Mifflin-St Jeor)", manual_t="معدّلة يدوياً", recalc="إعادة الحساب التلقائي",
        settings="الإعدادات", language="اللغة", region="المنطقة", saudi="المملكة العربية السعودية", logout="تبديل المستخدم",
        disc="سعراتي أداة تقديرية للتتبع وليست بديلاً عن الاستشارة الطبية.",
        who="من أنت؟", who_p="اكتب اسمك لفتح أو إنشاء حسابك", username="الاسم", go="متابعة",
        ob_t="لنحسب خطتك اليومية", start="ابدأ", saved="تم الحفظ", tap="الحلقة",
        greet=lambda h: "صباح الخير" if h < 12 else "مساء الخير",
    ),
    "en": dict(
        home="Home", logger="AI Logger", history="History", profile="Profile",
        breakfast="Breakfast", lunch="Lunch", dinner="Dinner", snack="Snacks",
        kcal="kcal", cal="Calories", protein="Protein", carbs="Carbs", fat="Fat", g="g",
        eaten="Eaten", target="Target", remaining="Remaining", left="left", over="over",
        today="Today", yesterday="Yesterday", journal="Food journal", macros="Macros",
        nothing="Nothing logged", est="Nutrition values are AI estimates and may not be exact; you can correct them.",
        ai_est="AI est.", manual="Manual", edited="Edited",
        welcome="What did you eat?", welcome_p="Describe your meal in Arabic or English and I'll break it down.",
        ph="Type what you ate, or ask me…", q=["What's left?", "Protein today?", "Suggest a meal", "Daily summary"],
        qm=["How many calories do I have left today?", "How much protein have I had today?", "Suggest a meal that fits my remaining macros today", "Give me a summary of my nutrition today"],
        analysis="Estimated breakdown", conf=dict(high="High confidence", medium="Medium confidence", low="Low confidence"),
        meal_total="Meal total", add="Add to today's log", dismiss="Dismiss", added="Added to your log", dismissed="Dismissed",
        grams="Amount (grams)", include="Include", slot="Meal", name="Name", save="Save", delete="Delete", add_manual="Add manually",
        added_msg="Added to {s}. You have {r} kcal left today.", over_msg="Added to {s}. You're {r} kcal over your target.",
        no_key="Anthropic API key not set (ANTHROPIC_API_KEY). You can still add food manually.", ai_fail="Couldn't analyze that right now. Try again.",
        nofood="I couldn't find any food in that.", last7="Last 7 days", avg="Daily average", pick_day="Pick a day", day_total="Day total",
        recent="Previous days", no_data="No records yet",
        personal="Personal info", age="Age", weight="Weight (kg)", height="Height (cm)", gender="Gender", male="Male", female="Female",
        activity="Activity level", goal="Goal",
        act=dict(sedentary="Sedentary", light="Lightly active (1–3 days)", moderate="Moderately active (3–5 days)", active="Very active (6–7 days)", athlete="Athlete / physical job"),
        goals=dict(loss="Fat loss", maintain="Maintenance", muscle="Muscle gain"),
        targets="Daily targets", auto_t="Calculated automatically (Mifflin-St Jeor)", manual_t="Manually adjusted", recalc="Recalculate automatically",
        settings="Settings", language="Language", region="Region", saudi="Saudi Arabia", logout="Switch user",
        disc="Sa'rati is an estimation tool and not a substitute for medical advice.",
        who="Who are you?", who_p="Enter your name to open or create your account", username="Name", go="Continue",
        ob_t="Let's calculate your daily plan", start="Start", saved="Saved", tap="Ring",
        greet=lambda h: "Good morning" if h < 12 else "Good afternoon" if h < 18 else "Good evening",
    ),
}


def L():
    return TXT[st.session_state.get("lang", "ar")]


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(n):
    return f"{round(float(n or 0)):,}"


def f1(n):
    n = round(float(n or 0), 1)
    return f"{n:,.1f}".rstrip("0").rstrip(".")


def now():
    return datetime.now(TZ)


def today():
    return now().date().isoformat()


# ───────────────────────── database ─────────────────────────
def _init_db():
    con = sqlite3.connect(DB_PATH)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, profile TEXT, created TEXT);
    CREATE TABLE IF NOT EXISTS meals(
        id TEXT PRIMARY KEY, user_id INTEGER NOT NULL, day TEXT NOT NULL, slot TEXT NOT NULL, name TEXT NOT NULL,
        grams REAL, kcal REAL, p REAL, c REAL, f REAL, src TEXT DEFAULT 'ai', edited INTEGER DEFAULT 0, ts REAL);
    CREATE INDEX IF NOT EXISTS ix_meals ON meals(user_id, day);
    """)
    con.commit()
    con.close()
    return True


def db():
    _init_db()
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def get_user(name):
    with db() as con:
        r = con.execute("SELECT * FROM users WHERE name=?", (name,)).fetchone()
        if not r:
            con.execute("INSERT INTO users(name,profile,created) VALUES(?,?,?)", (name, None, now().isoformat()))
            r = con.execute("SELECT * FROM users WHERE name=?", (name,)).fetchone()
        return dict(r)


def load_profile(uid):
    with db() as con:
        r = con.execute("SELECT profile FROM users WHERE id=?", (uid,)).fetchone()
    return json.loads(r["profile"]) if r and r["profile"] else None


def save_profile(uid, prof):
    with db() as con:
        con.execute("UPDATE users SET profile=? WHERE id=?", (json.dumps(prof, ensure_ascii=False), uid))


def add_item(uid, day, slot, it, src):
    with db() as con:
        con.execute("INSERT INTO meals VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (uuid.uuid4().hex, uid, day, slot, it["name"], it["grams"], it["kcal"], it["p"], it["c"], it["f"], src, int(it.get("edited", 0)), now().timestamp()))


def update_item(mid, **kw):
    with db() as con:
        con.execute(f"UPDATE meals SET {','.join(k + '=?' for k in kw)} WHERE id=?", (*kw.values(), mid))


def delete_item(mid):
    with db() as con:
        con.execute("DELETE FROM meals WHERE id=?", (mid,))


def day_items(uid, day):
    with db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM meals WHERE user_id=? AND day=? ORDER BY ts", (uid, day))]


def totals(uid, day):
    it = day_items(uid, day)
    return dict(kcal=sum(i["kcal"] for i in it), p=sum(i["p"] for i in it), c=sum(i["c"] for i in it), f=sum(i["f"] for i in it), n=len(it))


# ───────────────────────── nutrition logic ─────────────────────────
def calc_targets(p):
    bmr = 10 * p["weight"] + 6.25 * p["height"] - 5 * p["age"] + (5 if p["gender"] == "male" else -161)
    tdee = bmr * ACT[p["activity"]]
    k = tdee * 0.8 if p["goal"] == "loss" else tdee + 300 if p["goal"] == "muscle" else tdee
    k = max(1500 if p["gender"] == "male" else 1200, k)
    k = round(k / 10) * 10
    pg = round(p["weight"] * {"loss": 2.0, "muscle": 1.8}.get(p["goal"], 1.6))
    fg = round(max(p["weight"] * 0.7, k * 0.25 / 9))
    cg = max(50, round((k - pg * 4 - fg * 9) / 4))
    return dict(kcal=k, p=pg, c=cg, f=fg)


def slot_by_hour():
    h = now().hour
    return "breakfast" if h < 11 else "lunch" if h < 16 else "dinner" if h < 22 else "snack"


def num(v, d=0.0):
    try:
        return float(str(v).replace(",", "."))
    except Exception:
        return d


# ───────────────────────── AI ─────────────────────────
def build_prompt(text, uid, prof, history):
    tt, t0 = prof["targets"], totals(uid, today())
    entries = [dict(slot=i["slot"], name=i["name"], grams=round(i["grams"], 1), kcal=round(i["kcal"]), protein_g=round(i["p"], 1),
                    carbs_g=round(i["c"], 1), fat_g=round(i["f"], 1)) for i in day_items(uid, today())]
    week = []
    for k in range(6, -1, -1):
        d = (now().date() - timedelta(days=k)).isoformat()
        x = totals(uid, d)
        week.append(dict(date=d, kcal=round(x["kcal"]), protein_g=round(x["p"], 1), carbs_g=round(x["c"], 1), fat_g=round(x["f"], 1)))
    data = dict(
        now=now().isoformat(), app_language=st.session_state.lang, country="Saudi Arabia",
        user=dict(goal=prof["goal"], weight_kg=prof["weight"], height_cm=prof["height"], age=prof["age"], gender=prof["gender"]),
        daily_targets=dict(kcal=tt["kcal"], protein_g=tt["p"], carbs_g=tt["c"], fat_g=tt["f"]),
        today=dict(consumed=dict(kcal=round(t0["kcal"]), protein_g=round(t0["p"], 1), carbs_g=round(t0["c"], 1), fat_g=round(t0["f"], 1)),
                   remaining=dict(kcal=round(tt["kcal"] - t0["kcal"]), protein_g=round(tt["p"] - t0["p"], 1), carbs_g=round(tt["c"] - t0["c"], 1), fat_g=round(tt["f"] - t0["f"], 1)),
                   entries=entries),
        last_7_days=week)
    hist = "\n".join(history) or "(none)"
    return f"""You are the AI engine of a nutrition-tracking app used mostly in Saudi Arabia (Arabic and English). Classify the user's LATEST message and reply with ONE JSON object only — no markdown fences, no text outside the JSON.

JSON shape:
{{"type":"log|lookup|clarify|answer","message":"string","meal_slot":"breakfast|lunch|dinner|snack","confidence":"high|medium|low","items":[{{"name":"string","grams":0,"calories":0,"protein_g":0,"carbs_g":0,"fat_g":0,"note":"string"}}]}}

Types:
- "log": the user says they ate/drank something. Quantities are given or conventionally inferable (counted units like "2 eggs", "a cup of milk", "a medium fries"). items required.
- "lookup": the user asks how many calories / macros a food or meal has (not saying they ate it). items required.
- "clarify": food is mentioned but a key quantity cannot be reasonably inferred (e.g. "I ate rice", "some chicken"). Ask ONE short question in "message". items = []. Never pretend to know the amount.
- "answer": everything else — intake so far, what's remaining, summaries, meal suggestions, general nutrition. items = []. Use ONLY the numbers in USER_DATA for the user's log and targets; never recompute or invent logged foods. If nothing is logged, say so.

Rules for items:
- Split the meal into individual foods/ingredients. Each item: realistic edible weight in GRAMS (cooked weight for cooked foods unless the user says raw; liquids ml≈g) and values for exactly that weight.
- If the user gave grams, use them exactly. For counted units use typical standard weights and state the assumption in "note" (short, user's language).
- Use well-known reference nutrition values (USDA / typical Arab and Saudi dishes). These are ESTIMATES: round calories to the nearest 5 and macros to 1 decimal; never present them as exact. Calories must roughly equal 4*protein + 4*carbs + 9*fat.
- "message" for log/lookup: one short friendly line (max ~20 words) mentioning these are estimates. For answer: warm, concise (max ~120 words), plain text, short lines starting with "• " allowed; for meal suggestions give 2–3 options with approximate kcal/protein/carbs/fat fitting the remaining macros, labeled approximate.
- Language: reply (message AND item names/notes) in the language of the user's latest message. If unclear use app_language.
- meal_slot: from the user's words, else from the current time. confidence = how certain the portion sizes are. No medical claims.

USER_DATA:
{json.dumps(data, ensure_ascii=False)}

CONVERSATION SO FAR:
{hist}

LATEST USER MESSAGE:
{text}"""


def call_claude(prompt):
    import anthropic
    client = anthropic.Anthropic()
    r = client.messages.create(model=MODEL, max_tokens=1800, messages=[{"role": "user", "content": prompt}])
    return "".join(b.text for b in r.content if getattr(b, "type", "") == "text")


def parse_ai(raw):
    m = re.search(r"\{[\s\S]*\}", raw or "")
    try:
        o = json.loads(m.group(0) if m else raw)
    except Exception:
        return dict(type="answer", message=(raw or "")[:1500], items=[], slot=slot_by_hour(), confidence="medium")
    typ = o.get("type") if o.get("type") in ("log", "lookup", "clarify", "answer") else "answer"
    items = []
    for x in (o.get("items") or [])[:15]:
        g, p, c, f = num(x.get("grams")), max(0, num(x.get("protein_g"))), max(0, num(x.get("carbs_g"))), max(0, num(x.get("fat_g")))
        k = max(0, num(x.get("calories")))
        calc = 4 * p + 4 * c + 9 * f
        if calc > 0 and (k <= 0 or abs(k - calc) / calc > 0.2):
            k = calc  # keep calories consistent with macros
        if x.get("name") and g > 0:
            items.append(dict(id=uuid.uuid4().hex[:8], name=str(x["name"])[:80], grams=round(g, 1), kcal=round(k), p=round(p, 1), c=round(c, 1), f=round(f, 1), note=str(x.get("note", ""))[:160]))
    return dict(type=typ, message=str(o.get("message", ""))[:1500],
                slot=o.get("meal_slot") if o.get("meal_slot") in SLOTS else slot_by_hour(),
                confidence=o.get("confidence") if o.get("confidence") in ("high", "medium", "low") else "medium", items=items)


def ask_ai(text):
    s = st.session_state
    hist = []
    for m in s.chat[-8:]:
        if m["role"] == "user":
            hist.append("User: " + m["text"])
        elif m.get("kind") == "card":
            hist.append("Assistant: [showed estimate for: " + ", ".join(f"{i['name']} {i['grams']}g" for i in m["items"]) + (" — added to log" if m["state"] == "added" else "") + "]")
        else:
            hist.append("Assistant: " + m["text"])
    r = parse_ai(call_claude(build_prompt(text, s.uid, s.profile, hist)))
    if r["type"] in ("log", "lookup"):
        if not r["items"]:
            return dict(role="ai", kind="text", text=r["message"] or L()["nofood"])
        return dict(role="ai", kind="card", id=uuid.uuid4().hex[:8], text=r["message"], items=r["items"], slot=r["slot"], confidence=r["confidence"], state="pending")
    return dict(role="ai", kind="text", text=r["message"] or L()["ai_fail"])


# ───────────────────────── styling ─────────────────────────
def inject_css():
    rtl = st.session_state.lang == "ar"
    st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&family=Inter:wght@400;500;600;700&display=swap');
html, body, .stApp, .stApp p, .stApp label, .stApp span, .stApp div, .stApp input, .stApp textarea, .stApp button, .stApp h1, .stApp h2, .stApp h3 {{ font-family: {'"Tajawal","Inter"' if rtl else '"Inter","Tajawal"'}, -apple-system, "Segoe UI", sans-serif; }}
[data-testid="stIconMaterial"], .material-symbols-rounded, [class*="material-symbols"] {{ font-family: "Material Symbols Rounded", "Material Icons" !important; }}
[data-testid="stButtonGroup"] button {{ padding: 4px 10px; font-size: .82rem; min-height: 34px; }}
.stApp {{ direction: {'rtl' if rtl else 'ltr'}; }}
.block-container {{ max-width: 640px; padding: 0 1rem 5rem; }}
header[data-testid="stHeader"] {{ display: none !important; }}
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {{ display: none !important; }}
.stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp div[data-testid="stMarkdownContainer"] {{ text-align: start; }}
.num, .stNumberInput input, [data-testid="stMetricValue"] {{ unicode-bidi: plaintext; direction: ltr; font-variant-numeric: tabular-nums; }}
.stNumberInput input {{ text-align: center; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 22px !important; box-shadow: 0 1px 2px rgba(0,0,0,.04), 0 8px 24px rgba(0,0,0,.06); border: 1px solid color-mix(in srgb, currentColor 9%, transparent) !important; }}
.stButton > button, .stFormSubmitButton > button {{ border-radius: 14px; min-height: 46px; font-weight: 700; }}
button[kind="primary"], button[data-testid="stBaseButton-primary"] {{ background: #ff375f !important; border-color: #ff375f !important; color: #fff !important; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; justify-content: space-around; position: sticky; top: 0; z-index: 999; background: var(--background-color, inherit); backdrop-filter: blur(14px); }}
.stTabs [data-baseweb="tab"] {{ font-weight: 700; padding: 10px 6px; }}
.hello {{ opacity: .6; font-size: .85rem; font-weight: 500; }}
h1.big {{ margin: 0 0 .6rem; font-size: 2rem; font-weight: 800; letter-spacing: -.02em; }}
.ring {{ position: relative; width: 230px; height: 230px; margin: 4px auto; }}
.ring svg {{ width: 100%; height: 100%; transform: rotate(-90deg){' scaleY(-1)' if rtl else ''}; }}
.ring .bg {{ fill: none; stroke: color-mix(in srgb, currentColor 11%, transparent); stroke-width: 18; }}
.ring .fg {{ fill: none; stroke-width: 18; stroke-linecap: round; animation: grow 1.2s cubic-bezier(.22,.9,.24,1) both; filter: drop-shadow(0 4px 10px rgba(0,0,0,.18)); }}
@keyframes grow {{ from {{ stroke-dashoffset: var(--full); }} }}
.ring .mid {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }}
.ring .big {{ font-size: 3rem; font-weight: 800; line-height: 1; letter-spacing: -.03em; }}
.ring .lbl {{ margin-top: 6px; font-weight: 600; opacity: .65; }}
.stats {{ display: grid; grid-template-columns: repeat(3,1fr); gap: 8px; text-align: center; margin-top: 8px; }}
.stats div {{ background: color-mix(in srgb, currentColor 6%, transparent); border-radius: 16px; padding: 10px 4px; }}
.stats b {{ display: block; font-size: 1.15rem; }} .stats span {{ font-size: .75rem; opacity: .65; }}
.mrow {{ margin: 12px 0; }} .mrow .top {{ display: flex; justify-content: space-between; font-weight: 700; margin-bottom: 6px; }}
.mrow .top small {{ opacity: .6; font-weight: 500; }}
.bar {{ height: 10px; border-radius: 99px; background: color-mix(in srgb, currentColor 11%, transparent); overflow: hidden; }}
.bar i {{ display: block; height: 100%; border-radius: 99px; animation: w 1s cubic-bezier(.22,.9,.24,1) both; }}
@keyframes w {{ from {{ width: 0 }} }}
.dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-inline-end: 8px; }}
.slot {{ display: flex; justify-content: space-between; align-items: center; font-weight: 800; margin: 14px 0 4px; }}
.slot small {{ opacity: .6; font-weight: 600; }}
.item {{ display: flex; justify-content: space-between; gap: 10px; padding: 8px 0; border-bottom: 1px solid color-mix(in srgb, currentColor 9%, transparent); }}
.item .nm {{ font-weight: 700; }} .item .meta {{ font-size: .78rem; opacity: .7; display: flex; flex-wrap: wrap; gap: 4px 10px; margin-top: 3px; }}
.item .k {{ font-weight: 800; text-align: end; white-space: nowrap; }}
.tag {{ font-size: .65rem; font-weight: 800; padding: 1px 7px; border-radius: 6px; background: color-mix(in srgb, currentColor 10%, transparent); }}
.tag.ai {{ background: rgba(255,55,95,.14); color: #ff375f; }}
.badge {{ font-size: .72rem; font-weight: 800; padding: 3px 10px; border-radius: 99px; background: rgba(255,55,95,.14); color: #ff375f; }}
.tot {{ font-size: 1.6rem; font-weight: 800; }}
.empty {{ opacity: .45; font-size: .85rem; padding: 4px 0 8px; }}
.disc {{ opacity: .55; font-size: .75rem; line-height: 1.5; margin-top: 8px; }}
.sp {{ background: linear-gradient(135deg,#ff375f,#ff9f0a); width: 34px; height: 34px; border-radius: 12px; display: inline-grid; place-items: center; color: #fff; margin-inline-end: 8px; vertical-align: middle; }}
@media (max-width: 480px) {{ .ring {{ width: 210px; height: 210px; }} .ring .big {{ font-size: 2.7rem; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>""", unsafe_allow_html=True)


def ring_html(cur, tar, color, mode):
    R = 100
    C = 2 * 3.14159265 * R
    frac = min(1, cur / tar) if tar else 0
    left = tar - cur
    off = C * (1 - frac)
    big = abs(left) if mode == "left" else cur
    lbl = (L()["left"] if left >= 0 else L()["over"]) if mode == "left" else L()["eaten"]
    col = "#ff453a" if left < 0 else color
    return (f'<div class="ring"><svg viewBox="0 0 240 240"><circle class="bg" cx="120" cy="120" r="{R}"/>'
            f'<circle class="fg" cx="120" cy="120" r="{R}" stroke="{col}" stroke-dasharray="{C:.1f}" stroke-dashoffset="{off:.1f}" style="--full:{C:.1f}"/></svg>'
            f'<div class="mid"><div class="big num">{fmt(big)}</div><div class="lbl">{esc(lbl)}</div></div></div>')


def macro_tags(i):
    return "".join(f'<span><span class="dot" style="background:{COL[k]};width:6px;height:6px;margin-inline-end:4px"></span><span class="num">{f1(i[k])}{L()["g"]}</span></span>' for k in ("p", "c", "f"))


# ───────────────────────── components ─────────────────────────
def edit_popover(it, kp):
    t = L()
    with st.popover("✎", use_container_width=False):
        with st.form(f"{kp}_f_{it['id']}"):
            nm = st.text_input(t["name"], it["name"])
            g = st.number_input(t["grams"], 0.0, 5000.0, float(it["grams"]), 1.0)
            c1, c2 = st.columns(2)
            k = c1.number_input(f"{t['cal']}", 0, 6000, int(round(it["kcal"])))
            p = c2.number_input(f"{t['protein']} ({t['g']})", 0.0, 500.0, float(it["p"]), 0.5)
            ca = c1.number_input(f"{t['carbs']} ({t['g']})", 0.0, 800.0, float(it["c"]), 0.5)
            fa = c2.number_input(f"{t['fat']} ({t['g']})", 0.0, 500.0, float(it["f"]), 0.5)
            sl = st.selectbox(t["slot"], SLOTS, SLOTS.index(it["slot"]), format_func=lambda s: t[s])
            a, b = st.columns(2)
            ok = a.form_submit_button(t["save"], type="primary", use_container_width=True)
            rm = b.form_submit_button(t["delete"], use_container_width=True)
        if ok:
            vals = dict(kcal=k, p=p, c=ca, f=fa)
            unchanged = round(k) == round(it["kcal"]) and abs(p - it["p"]) < .05 and abs(ca - it["c"]) < .05 and abs(fa - it["f"]) < .05
            if unchanged and g != it["grams"] and it["grams"] > 0:  # grams only → rescale
                r = g / it["grams"]
                vals = dict(kcal=round(it["kcal"] * r), p=round(it["p"] * r, 1), c=round(it["c"] * r, 1), f=round(it["f"] * r, 1))
            edited = 1 if (not unchanged) or it["edited"] else 0
            update_item(it["id"], name=nm.strip() or it["name"], grams=g, slot=sl, edited=edited, **vals)
            st.rerun()
        if rm:
            delete_item(it["id"])
            st.rerun()


def add_popover(uid, day, slot, kp):
    t = L()
    with st.popover("＋"):
        with st.form(f"{kp}_add_{slot}"):
            nm = st.text_input(t["name"])
            g = st.number_input(t["grams"], 0.0, 5000.0, 100.0, 1.0)
            c1, c2 = st.columns(2)
            k = c1.number_input(t["cal"], 0, 6000, 0)
            p = c2.number_input(f"{t['protein']} ({t['g']})", 0.0, 500.0, 0.0, 0.5)
            ca = c1.number_input(f"{t['carbs']} ({t['g']})", 0.0, 800.0, 0.0, 0.5)
            fa = c2.number_input(f"{t['fat']} ({t['g']})", 0.0, 500.0, 0.0, 0.5)
            ok = st.form_submit_button(t["add_manual"], type="primary", use_container_width=True)
        if ok and nm.strip() and g > 0:
            add_item(uid, day, slot, dict(name=nm.strip(), grams=g, kcal=k, p=p, c=ca, f=fa), "manual")
            st.rerun()


def journal(uid, day, kp):
    t = L()
    items = day_items(uid, day)
    for s in SLOTS:
        its = [i for i in items if i["slot"] == s]
        tk = sum(i["kcal"] for i in its)
        h, a = st.columns([5, 1], vertical_alignment="center")
        h.markdown(f'<div class="slot"><span>{esc(t[s])}</span><small class="num">{fmt(tk) + " " + t["kcal"] if tk else ""}</small></div>', unsafe_allow_html=True)
        with a:
            add_popover(uid, day, s, kp)
        if not its:
            st.markdown(f'<div class="empty">{esc(t["nothing"])}</div>', unsafe_allow_html=True)
        for i in its:
            tag = f'<span class="tag">{t["edited"]}</span>' if i["edited"] else f'<span class="tag ai">{t["ai_est"]}</span>' if i["src"] == "ai" else f'<span class="tag">{t["manual"]}</span>'
            c1, c2 = st.columns([6, 1], vertical_alignment="center")
            c1.markdown(f'<div class="item"><div><div class="nm">{esc(i["name"])}</div><div class="meta"><span class="num">{f1(i["grams"])} {t["g"]}</span>{macro_tags(i)}{tag}</div></div>'
                        f'<div class="k num">{"≈" if i["src"] == "ai" and not i["edited"] else ""}{fmt(i["kcal"])}<br><small style="opacity:.6;font-weight:500">{t["kcal"]}</small></div></div>', unsafe_allow_html=True)
            with c2:
                edit_popover(i, kp)


def card_ui(m):
    t = L()
    s = st.session_state
    with st.container(border=True):
        st.markdown(f'<span class="badge">{esc(t["analysis"])} · {esc(t["ai_est"])}</span> <span class="disc">{esc(t["conf"][m["confidence"]])}</span>', unsafe_allow_html=True)
        tot = dict(kcal=0, p=0, c=0, f=0)
        pend = m["state"] == "pending"
        for it in m["items"]:
            g = it["grams"]
            if pend:
                c1, c2 = st.columns([4, 2], vertical_alignment="bottom")
                on = c1.checkbox(it["name"], True, key=f"inc_{m['id']}_{it['id']}")
                g = c2.number_input(t["grams"], 1.0, 5000.0, float(it["grams"]), 5.0, key=f"g_{m['id']}_{it['id']}", label_visibility="collapsed")
            else:
                on = it.get("keep", True)
            r = g / it["grams"] if it["grams"] else 1
            cur = dict(kcal=round(it["kcal"] * r), p=round(it["p"] * r, 1), c=round(it["c"] * r, 1), f=round(it["f"] * r, 1))
            it["_cur"], it["_g"], it["_on"] = cur, g, on
            if on:
                for k in tot:
                    tot[k] += cur[k]
            st.markdown(f'<div class="item" style="opacity:{1 if on else .35}"><div>{"" if pend else f"<div class=nm>{esc(it["name"])}</div>"}<div class="meta">'
                        f'{"<span>" + esc(it["note"]) + "</span>" if it["note"] else ""}{macro_tags(cur)}</div></div><div class="k num">≈{fmt(cur["kcal"])}<br><small style="opacity:.6;font-weight:500">{t["kcal"]}</small></div></div>', unsafe_allow_html=True)
        st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:center;padding-top:8px"><span class="tot num">≈{fmt(tot["kcal"])} <small style="font-size:.8rem;opacity:.6">{t["kcal"]}</small></span>'
                    f'<span class="num" style="font-weight:700;font-size:.85rem">P {f1(tot["p"])} · C {f1(tot["c"])} · F {f1(tot["f"])}</span></div>', unsafe_allow_html=True)
        if pend:
            m["slot"] = st.selectbox(t["slot"], SLOTS, SLOTS.index(m["slot"]), format_func=lambda x: t[x], key=f"sl_{m['id']}")
            a, b = st.columns([2, 1])
            if a.button(t["add"], type="primary", use_container_width=True, key=f"ok_{m['id']}"):
                for it in m["items"]:
                    if it["_on"]:
                        add_item(s.uid, today(), m["slot"], dict(name=it["name"], grams=it["_g"], **it["_cur"]), "ai")
                m["state"] = "added"
                rem = s.profile["targets"]["kcal"] - totals(s.uid, today())["kcal"]
                s.chat.append(dict(role="ai", kind="text", text=(t["added_msg"] if rem >= 0 else t["over_msg"]).format(s=t[m["slot"]], r=fmt(abs(rem)))))
                st.rerun()
            if b.button(t["dismiss"], use_container_width=True, key=f"no_{m['id']}"):
                m["state"] = "dismissed"
                st.rerun()
        else:
            st.caption(("✓ " + t["added"]) if m["state"] == "added" else t["dismissed"])
        st.markdown(f'<div class="disc">{esc(t["est"])}</div>', unsafe_allow_html=True)


# ───────────────────────── pages ─────────────────────────
def page_home():
    t, s = L(), st.session_state
    tt, T0 = s.profile["targets"], totals(s.uid, today())
    st.markdown(f'<div class="hello">{esc(t["greet"](now().hour))} · {now().strftime("%A %d %B") if s.lang == "en" else now().strftime("%d/%m/%Y")}</div><h1 class="big">{esc(t["today"])}</h1>', unsafe_allow_html=True)
    names = {"kcal": t["cal"], "p": t["protein"], "c": t["carbs"], "f": t["fat"]}
    with st.container(border=True):
        metric = st.segmented_control("m", list(names), default="kcal", format_func=lambda k: names[k], key="metric", label_visibility="collapsed") or "kcal"
        mode = st.session_state.setdefault("ring_mode", "left")
        cur, tar = T0[metric], tt[metric]
        unit = t["kcal"] if metric == "kcal" else t["g"]
        st.markdown(ring_html(cur, tar, COL[metric], mode), unsafe_allow_html=True)
        if st.button(f"⇄ {t['eaten']} / {t['remaining']}", use_container_width=True, key="ringtoggle"):
            st.session_state.ring_mode = "eaten" if mode == "left" else "left"
            st.rerun()
        st.markdown(f'<div class="stats"><div><b class="num">{fmt(cur)}</b><span>{t["eaten"]}</span></div><div><b class="num">{fmt(tar)}</b><span>{t["target"]} ({unit})</span></div>'
                    f'<div><b class="num" style="{"color:#ff453a" if tar - cur < 0 else ""}">{fmt(tar - cur)}</b><span>{t["remaining"]}</span></div></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["macros"])}</b>', unsafe_allow_html=True)
        for k in ("p", "c", "f"):
            pc = min(100, T0[k] / tt[k] * 100) if tt[k] else 0
            colr = "#ff453a" if T0[k] > tt[k] else COL[k]
            st.markdown(f'<div class="mrow"><div class="top"><span><span class="dot" style="background:{COL[k]}"></span>{esc(names[k])}</span><span class="num">{f1(T0[k])} <small>/ {f1(tt[k])} {t["g"]}</small></span></div>'
                        f'<div class="bar"><i style="width:{pc:.1f}%;background:{colr}"></i></div></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="disc">{esc(t["est"])}</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["journal"])}</b>', unsafe_allow_html=True)
        journal(s.uid, today(), "h")


def page_logger():
    t, s = L(), st.session_state
    st.markdown(f'<h1 class="big"><span class="sp">✦</span>{esc(t["logger"])}</h1>', unsafe_allow_html=True)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        st.warning(t["no_key"])
    if not s.chat:
        st.markdown(f'<div style="text-align:center;padding:8px 0 4px"><h3>{esc(t["welcome"])}</h3><div class="disc" style="font-size:.9rem">{esc(t["welcome_p"])}</div></div>', unsafe_allow_html=True)
        ex = ["أكلت 200 جرام رز و150 جرام دجاج مشوي", "أكلت بيضتين وخبزتين صامولي", "I ate 2 burgers and a medium fries"]
        for n, e in enumerate(ex):
            if st.button(e, key=f"ex{n}", use_container_width=True):
                s.pending_msg = e
                st.rerun()
    for m in s.chat:
        if m["role"] == "user":
            with st.chat_message("user"):
                st.markdown(f'<div dir="auto">{esc(m["text"])}</div>', unsafe_allow_html=True)
        else:
            with st.chat_message("assistant"):
                if m.get("text"):
                    st.markdown(f'<div dir="auto" style="white-space:pre-wrap">{esc(m["text"])}</div>', unsafe_allow_html=True)
                if m.get("kind") == "card":
                    card_ui(m)
    cols = st.columns(2)
    for n, q in enumerate(t["q"]):
        if cols[n % 2].button(q, key=f"q{n}", use_container_width=True):
            s.pending_msg = t["qm"][n]
            st.rerun()
    typed = st.chat_input(t["ph"], key="chat_in")
    msg = typed or s.pop("pending_msg", None)
    if msg:
        s.chat.append(dict(role="user", text=msg))
        try:
            with st.spinner("…"):
                if not os.environ.get("ANTHROPIC_API_KEY"):
                    raise RuntimeError("no key")
                s.chat.append(ask_ai(msg))
        except Exception as e:  # noqa
            s.chat.append(dict(role="ai", kind="text", text=t["no_key"] if "no key" in str(e) else t["ai_fail"]))
        st.rerun()


def page_history():
    t, s = L(), st.session_state
    tt = s.profile["targets"]
    days = [(now().date() - timedelta(days=k)).isoformat() for k in range(6, -1, -1)]
    tots = [totals(s.uid, d) for d in days]
    with_data = [x for x in tots if x["n"]]
    avg = sum(x["kcal"] for x in with_data) / len(with_data) if with_data else 0
    st.markdown(f'<div class="hello">{esc(t["avg"])}: <span class="num">{fmt(avg)}</span> {t["kcal"]}</div><h1 class="big">{esc(t["history"])}</h1>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["last7"])}</b>', unsafe_allow_html=True)
        fig = go.Figure(go.Bar(x=[d[5:] for d in days], y=[round(x["kcal"]) for x in tots], marker_color=[COL["kcal"] if x["kcal"] <= tt["kcal"] else "#ff453a" for x in tots], marker_cornerradius=8))
        fig.add_hline(y=tt["kcal"], line_dash="dot", annotation_text=f'{t["target"]} {tt["kcal"]}', annotation_position="top left")
        fig.update_layout(height=230, margin=dict(l=0, r=0, t=24, b=0), showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          font=dict(family="Tajawal, Inter, sans-serif"), yaxis=dict(gridcolor="rgba(128,128,128,.2)"), xaxis=dict(type="category"))
        st.plotly_chart(fig, use_container_width=True, config=dict(displayModeBar=False))
    d = st.date_input(t["pick_day"], value=now().date(), max_value=now().date(), key="hist_day")
    day = d.isoformat()
    x = totals(s.uid, day)
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["day_total"])}</b><div class="stats" style="grid-template-columns:repeat(4,1fr)"><div><b class="num">{fmt(x["kcal"])}</b><span>{t["kcal"]}</span></div>'
                    + "".join(f'<div><b class="num" style="color:{COL[k]}">{f1(x[k])}</b><span>{t[n]}</span></div>' for k, n in (("p", "protein"), ("c", "carbs"), ("f", "fat"))) + '</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["journal"])}</b>', unsafe_allow_html=True)
        journal(s.uid, day, "hist")
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["recent"])}</b>', unsafe_allow_html=True)
        rec = [(dd, totals(s.uid, dd)) for dd in ((now().date() - timedelta(days=k)).isoformat() for k in range(30))]
        rec = [r for r in rec if r[1]["n"]]
        if not rec:
            st.markdown(f'<div class="empty">{esc(t["no_data"])}</div>', unsafe_allow_html=True)
        for dd, xx in rec:
            pc = min(100, xx["kcal"] / tt["kcal"] * 100)
            st.markdown(f'<div class="item"><div style="flex:1"><div class="nm num">{dd}</div><div class="bar" style="margin-top:6px"><i style="width:{pc:.0f}%;background:{COL["kcal"]}"></i></div>'
                        f'<div class="meta">{macro_tags(dict(p=xx["p"], c=xx["c"], f=xx["f"]))}</div></div><div class="k num">{fmt(xx["kcal"])}<br><small style="opacity:.6;font-weight:500">{t["kcal"]}</small></div></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="disc">{esc(t["est"])}</div>', unsafe_allow_html=True)


def profile_form(prof, uid=None, onboarding=False):
    t = L()
    prof = prof or dict(age=28, weight=75.0, height=175, gender="male", activity="light", goal="maintain")
    with st.form("profile_form"):
        c1, c2, c3 = st.columns(3)
        age = c1.number_input(t["age"], 14, 100, int(prof["age"]))
        w = c2.number_input(t["weight"], 30.0, 250.0, float(prof["weight"]), 0.5)
        h = c3.number_input(t["height"], 120, 230, int(prof["height"]))
        gender = st.radio(t["gender"], ["male", "female"], index=["male", "female"].index(prof["gender"]), format_func=lambda x: t[x], horizontal=True)
        act = st.selectbox(t["activity"], list(ACT), index=list(ACT).index(prof["activity"]), format_func=lambda x: t["act"][x])
        goal = st.radio(t["goal"], list(t["goals"]), index=list(t["goals"]).index(prof["goal"]), format_func=lambda x: t["goals"][x], horizontal=True)
        ok = st.form_submit_button(t["start"] if onboarding else t["save"], type="primary", use_container_width=True)
    return ok, dict(age=age, weight=w, height=h, gender=gender, activity=act, goal=goal)


def page_profile():
    t, s = L(), st.session_state
    p = s.profile
    st.markdown(f'<div class="hello">{esc(t["saudi"])} · {esc(s.uname)}</div><h1 class="big">{esc(t["profile"])}</h1>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["personal"])}</b>', unsafe_allow_html=True)
        ok, new = profile_form(p)
        if ok:
            p.update(new)
            if not p.get("manual"):
                p["targets"] = calc_targets(p)
            save_profile(s.uid, p)
            st.toast(t["saved"])
            st.rerun()
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["targets"])}</b> <span class="disc">{esc(t["manual_t"] if p.get("manual") else t["auto_t"])}</span>', unsafe_allow_html=True)
        with st.form("targets_form"):
            tt = p["targets"]
            a, b = st.columns(2)
            k = a.number_input(f"{t['cal']} ({t['kcal']})", 800, 8000, int(tt["kcal"]), 10)
            pr = b.number_input(f"{t['protein']} ({t['g']})", 0, 500, int(tt["p"]))
            ca = a.number_input(f"{t['carbs']} ({t['g']})", 0, 1000, int(tt["c"]))
            fa = b.number_input(f"{t['fat']} ({t['g']})", 0, 500, int(tt["f"]))
            if st.form_submit_button(t["save"], type="primary", use_container_width=True):
                p["targets"] = dict(kcal=k, p=pr, c=ca, f=fa)
                p["manual"] = p["targets"] != calc_targets(p)
                save_profile(s.uid, p)
                st.toast(t["saved"])
                st.rerun()
        if p.get("manual") and st.button(t["recalc"], use_container_width=True):
            p["targets"], p["manual"] = calc_targets(p), False
            save_profile(s.uid, p)
            st.rerun()
    with st.container(border=True):
        st.markdown(f'<b>{esc(t["settings"])}</b>', unsafe_allow_html=True)
        lang = st.radio(t["language"], ["ar", "en"], index=["ar", "en"].index(s.lang), format_func=lambda x: "العربية" if x == "ar" else "English", horizontal=True)
        if lang != s.lang:
            s.lang = lang
            p["lang"] = lang
            save_profile(s.uid, p)
            st.rerun()
        st.markdown(f'{esc(t["region"])}: **{esc(t["saudi"])}** · kg · g · cm')
        if st.button(t["logout"], use_container_width=True):
            st.query_params.clear()
            for key in ("uid", "uname", "profile", "chat"):
                s.pop(key, None)
            st.rerun()
    st.markdown(f'<div class="disc" style="text-align:center">{esc(t["disc"])}</div>', unsafe_allow_html=True)


# ───────────────────────── main ─────────────────────────
def main():
    st.set_page_config(page_title="سعراتي · Sa'rati", page_icon="🥗", layout="centered")
    s = st.session_state
    s.setdefault("lang", "ar")
    s.setdefault("chat", [])
    if "uid" not in s and st.query_params.get("u"):
        u = get_user(st.query_params["u"][:40])
        s.uid, s.uname = u["id"], u["name"]
    inject_css()
    t = L()
    if "uid" not in s:
        st.markdown(f'<h1 class="big"><span class="sp">✦</span>{esc(t["who"])}</h1><div class="disc" style="font-size:.9rem">{esc(t["who_p"])}</div>', unsafe_allow_html=True)
        with st.form("login"):
            name = st.text_input(t["username"], max_chars=40)
            ok = st.form_submit_button(t["go"], type="primary", use_container_width=True)
        if ok and name.strip():
            u = get_user(name.strip())
            s.uid, s.uname = u["id"], u["name"]
            st.query_params["u"] = u["name"]
            st.rerun()
        st.radio(t["language"], ["ar", "en"], index=["ar", "en"].index(s.lang), format_func=lambda x: "العربية" if x == "ar" else "English", horizontal=True, key="lang_pick",
                 on_change=lambda: s.update(lang=s.lang_pick))
        return
    if "profile" not in s:
        s.profile = load_profile(s.uid)
        if s.profile and s.profile.get("lang"):
            s.lang = s.profile["lang"]
            st.rerun()
    if not s.profile:
        st.markdown(f'<h1 class="big">{esc(t["ob_t"])}</h1>', unsafe_allow_html=True)
        st.radio(t["language"], ["ar", "en"], index=["ar", "en"].index(s.lang), format_func=lambda x: "العربية" if x == "ar" else "English", horizontal=True, key="lang_pick",
                 on_change=lambda: s.update(lang=s.lang_pick))
        with st.container(border=True):
            ok, new = profile_form(None, onboarding=True)
        if ok:
            new["targets"], new["manual"], new["lang"] = calc_targets(new), False, s.lang
            save_profile(s.uid, new)
            s.profile = new
            st.rerun()
        st.markdown(f'<div class="disc">{esc(t["est"])}</div>', unsafe_allow_html=True)
        return
    tabs = st.tabs([t["home"], t["logger"], t["history"], t["profile"]])
    with tabs[0]:
        page_home()
    with tabs[1]:
        page_logger()
    with tabs[2]:
        page_history()
    with tabs[3]:
        page_profile()


main()
