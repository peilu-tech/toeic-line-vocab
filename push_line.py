"""多益單字 LINE 推播（含循環複習）
每次執行送出一則訊息：
  - 🆕 新字 NEW_PER_PUSH 個（完整：中文、例句、譯、情境）
  - 🔁 到期複習 REVIEW_PER_PUSH 個（完整，含例句），合計 10 字
  - ⚡ 其他到期的字以「單字｜中文」快速複習，最多 QUICK_PER_PUSH 個
每個字推過後，依序在 1、3、7、14、30、60 天後再次複習。
有 "group" 欄位的字是「同義字組」：整組在同一則一起出現、一起複習，只佔一個名額。
複習積太多（超過 BACKLOG_LIMIT）時，新字減為 3 個，多的名額給複習。
環境變數：LINE_CHANNEL_ACCESS_TOKEN、LINE_USER_ID
用法：python push_line.py toeic_wordbank.json
"""
import json, os, sys, urllib.request, urllib.error, urllib.parse
from datetime import datetime, timezone, timedelta

INTERVALS = [1, 3, 7, 14, 30, 60]          # 天
NEW_PER_PUSH = int(os.environ.get("NEW_PER_PUSH", "6"))
REVIEW_PER_PUSH = int(os.environ.get("REVIEW_PER_PUSH", "4"))
QUICK_PER_PUSH = int(os.environ.get("QUICK_PER_PUSH", "15"))
BACKLOG_LIMIT = 80
TARGET = 7000
TW = timezone(timedelta(hours=8))
DRY = os.environ.get("DRY_RUN") == "1"

if not DRY:
    for k in ("LINE_CHANNEL_ACCESS_TOKEN", "LINE_USER_ID"):
        if not os.environ.get(k, "").strip():
            sys.exit(f"缺少 GitHub Secret：{k}（請到 Settings → Secrets → Actions 新增）")

# 排程若被 GitHub 延遲到晚上 21 點後或早上 7 點前，就跳過這次（手動觸發不受限）
_h = datetime.now(TW).hour
if os.environ.get("GITHUB_EVENT") in ("schedule", "repository_dispatch") and not (7 <= _h < 21):
    print(f"安靜時段 {_h} 點，跳過"); sys.exit(0)

path = sys.argv[1] if len(sys.argv) > 1 else "toeic_wordbank.json"
words = json.load(open(path, encoding="utf-8"))
now = datetime.now(TW)
today = now.date()

# 防重複：排程／外部觸發時，若 50 分鐘內已推過就跳過（手動觸發不受限）
if os.environ.get("GITHUB_EVENT") in ("schedule", "repository_dispatch"):
    _last = max((w.get("last_pushed") or "" for w in words), default="")
    if _last and now - datetime.strptime(_last, "%Y-%m-%d %H:%M").replace(tzinfo=TW) < timedelta(minutes=50):
        print(f"{_last} 剛推過，跳過"); sys.exit(0)


def say(w):
    """發音連結：單字 → Cambridge 劍橋詞典（真人英/美音）；片語 → Google 翻譯（按喇叭）"""
    e = w["english"].strip()
    if " " not in e:
        slug = e.lower().replace("é", "e")
        return ("https://dictionary.cambridge.org/zht/" + urllib.parse.quote("詞典/英語-漢語-繁體/")
                + urllib.parse.quote(slug))
    return "https://translate.google.com/?sl=en&tl=zh-TW&op=translate&text=" + urllib.parse.quote(e)


def head(w):
    return f"{w['english']} {w.get('kk', '')}".rstrip()


_NUMS = "①②③④⑤⑥⑦⑧⑨⑩"


def fmt(c):
    """句型：【多益例句】另起一行，每句例句（①②③…）各自換行"""
    if "【多益例句】" not in c:
        return c
    pre, ex = c.split("【多益例句】", 1)
    for n in _NUMS:
        ex = ex.replace(n, "\n" + n)
    return pre.rstrip() + "\n【多益例句】" + ex


def short(c):
    """快速複習只顯示句型的第一段（【結構】之前），避免長句型把其他字擠掉"""
    return c.split("【", 1)[0].strip() or c[:60]


def add_days(d, n):
    return (d + timedelta(days=n)).isoformat()


# 舊資料補欄位（stage = 已複習輪數，next_review = 下次複習日）
for w in words:
    if "stage" not in w:
        w["stage"] = min(w.get("push_count", 0), len(INTERVALS))
    if "next_review" not in w:
        if w["stage"] and w.get("last_pushed"):
            last = datetime.strptime(w["last_pushed"][:10], "%Y-%m-%d").date()
            w["next_review"] = add_days(last, INTERVALS[w["stage"] - 1])
        else:
            w["next_review"] = ""

# 同義字組：有 "group" 欄位的字整組一起推、一起複習（只用第一個到期／最早的成員當代表佔一個名額）
GROUPS = {}
for w in sorted(words, key=lambda w: w["id"]):
    if w.get("group"):
        GROUPS.setdefault(w["group"], []).append(w)


def one_per_group(ws):
    seen, out = set(), []
    for w in ws:
        g = w.get("group")
        if g:
            if g in seen:
                continue
            seen.add(g)
        out.append(w)
    return out


due = one_per_group(sorted((w for w in words if w["stage"] > 0 and w["next_review"] <= today.isoformat()),
                           key=lambda w: (w["next_review"], w["stage"], w["id"])))
# 新字：各來源（圖片片語、主題單字、每日新增…）輪流出，避免連續好幾天都是同一類
_groups = {}
for w in sorted((w for w in words if w["stage"] == 0), key=lambda w: w["id"]):
    _groups.setdefault(w.get("source", ""), []).append(w)
# 帕克多益影片單字：每 3 個新字固定 1 個（來源多，只靠輪流會排到好幾個月後才出現）；依影片順序出
_parker = [w for k in list(_groups) if k.endswith("_parker.tsv") for w in _groups.pop(k)]
_others = [w for tup in __import__("itertools").zip_longest(*_groups.values()) for w in tup if w]
_mixed = []
while _parker or _others:
    _mixed += _others[:2] + _parker[:1]
    _others, _parker = _others[2:], _parker[1:]
new = one_per_group(_mixed)
_due_groups = {w.get("group") for w in due if w.get("group")}
new = [w for w in new if not w.get("group") or w["group"] not in _due_groups]

TOTAL = NEW_PER_PUSH + REVIEW_PER_PUSH
if len(due) > BACKLOG_LIMIT:
    n_new = 3
else:                                       # 複習不足 4 個時，用新字補滿 10 個
    n_new = max(NEW_PER_PUSH, TOTAL - len(due))
pick_new = new[:n_new]
n_rev = NEW_PER_PUSH + REVIEW_PER_PUSH - len(pick_new)
pick_rev = due[:n_rev]
pick_quick = due[n_rev:n_rev + QUICK_PER_PUSH]
if not pick_new and not pick_rev:          # 都沒有：挑最久沒看的
    pick_rev = sorted(words, key=lambda w: (w.get("last_pushed") or "", w["id"]))[:10]

learned = sum(1 for w in words if w["stage"] > 0)
lines = [f"📚 多益 860｜{now:%m/%d %H:%M}",
         f"已學 {learned}｜單字庫 {len(words)}／{TARGET}｜待複習 {len(due)}"]
def members(w):
    return GROUPS[w["group"]] if w.get("group") else [w]


def group_block(w, full):
    g = w["group"]
    if g.startswith("易混淆"):                # 長得像、容易看錯的字
        title = f"⚠️ 易混淆字｜{g.split('：', 1)[-1]}"
    elif "近似字" in g:                       # 意思相近但不完全相同
        title = f"🔍 近似字｜{g.replace('（近似字）', '')}"
    else:
        title = f"🔗 同義字組｜{g}"
    out = [f"\n{title}" + ("" if full else f"（第 {w['stage']} 輪）")]
    for m in members(w):
        out.append(f"• {head(m)}｜{fmt(m['chinese'])}")
        if full:
            out.append(f"  例：{m['example']}\n  譯：{m['example_zh']}")
    return "\n".join(out)


if pick_new:
    lines.append("\n🆕 新字")
    for w in pick_new:
        if w.get("group"):
            lines.append(group_block(w, True)); continue
        lines.append(f"\n🔹 {head(w)}\n{fmt(w['chinese'])}\n🔊 {say(w)}\n例：{w['example']}\n譯：{w['example_zh']}\n情境：{w['topic']}"
                     + (f"｜相關：{w['opposite']}" if w.get("opposite") else ""))
if pick_rev:
    lines.append("\n🔁 複習（先想中文再往下看）")
    for w in pick_rev:
        if w.get("group"):
            lines.append(group_block(w, False)); continue
        lines.append(f"\n🔸 {head(w)}（第 {w['stage']} 輪）\n🔊 {say(w)}\n→ {fmt(w['chinese'])}\n例：{w['example']}")
if pick_quick:
    lines.append("\n⚡ 快速複習")
    for w in pick_quick:
        if w.get("group"):
            lines.append(f"・{w['group']}：" + " / ".join(m["english"] for m in members(w))); continue
        lines.append(f"・{head(w)}｜{short(w['chinese'])}")
# LINE 單則上限 5000 字：依行切成多則（一次 push 最多 5 則，仍算 1 次推播額度）
msgs, cur = [], ""
for ln in "\n".join(lines).split("\n"):
    if len(cur) + len(ln) + 1 > 4900 and cur:
        msgs.append(cur); cur = ""
    cur = (cur + "\n" + ln) if cur else ln
msgs.append(cur)
msgs = [m[:4900] for m in msgs[:5]]
text = "\n\n────────\n\n".join(msgs)

if DRY:
    print(text)
else:
    req = urllib.request.Request(
        "https://api.line.me/v2/bot/message/push",
        data=json.dumps({"to": os.environ["LINE_USER_ID"].strip(),
                         "messages": [{"type": "text", "text": m} for m in msgs]}).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ["LINE_CHANNEL_ACCESS_TOKEN"].strip()})
    try:
        with urllib.request.urlopen(req) as r:
            print("LINE", r.status)
    except urllib.error.HTTPError as e:
        sys.exit(f"LINE API 錯誤 {e.code}: {e.read().decode()}")

stamp = now.strftime("%Y-%m-%d %H:%M")
for w in pick_new + pick_rev + pick_quick:
    for m in members(w):                   # 同義字組：每個成員各自進一輪（已學過的字不會被打回第 1 輪）
        stage = min(max(m["stage"], w["stage"]) + 1, len(INTERVALS)) if m is not w else min(w["stage"] + 1, len(INTERVALS))
        m["push_count"] = m.get("push_count", 0) + 1
        m["last_pushed"] = stamp
        m["stage"] = stage
        m["next_review"] = add_days(today, INTERVALS[stage - 1])
json.dump(words, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
