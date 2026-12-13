"""每次執行：從單字庫挑出最久沒複習的 N 個單字/片語，組成一則訊息推播到 LINE。
環境變數：LINE_CHANNEL_ACCESS_TOKEN、LINE_USER_ID、(選填) WORDS_PER_PUSH，預設 5
用法：python push_line.py toeic_wordbank.json
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

TW = timezone(timedelta(hours=8))
for k in ("LINE_CHANNEL_ACCESS_TOKEN", "LINE_USER_ID"):
    if not os.environ.get(k, "").strip():
        sys.exit(f"缺少 GitHub Secret：{k}（請到 Settings → Secrets → Actions 新增）")
path = sys.argv[1] if len(sys.argv) > 1 else "toeic_wordbank.json"
n = int(os.environ.get("WORDS_PER_PUSH", "5"))
words = json.load(open(path, encoding="utf-8"))

# 優先：推播次數最少 → 最久沒推過
pick = sorted(words, key=lambda w: (w["push_count"], w["last_pushed"] or "", w["id"]))[:n]
now = datetime.now(TW)
lines = [f"📚 多益 860 複習 {now:%m/%d %H:%M}（共 {len(words)} 字）"]
for w in pick:
    lines.append(f"\n🔹 {w['english']}｜{w['chinese']}\n例：{w['example']}\n譯：{w['example_zh']}\n情境：{w['topic']}　↔ {w['opposite']}")
text = "\n".join(lines)[:4900]

req = urllib.request.Request(
    "https://api.line.me/v2/bot/message/push",
    data=json.dumps({"to": os.environ["LINE_USER_ID"].strip(),
                     "messages": [{"type": "text", "text": text}]}).encode(),
    headers={"Content-Type": "application/json",
             "Authorization": "Bearer " + os.environ["LINE_CHANNEL_ACCESS_TOKEN"]})
try:
    with urllib.request.urlopen(req) as r:
        print("LINE", r.status)
except urllib.error.HTTPError as e:
    sys.exit(f"LINE API 錯誤 {e.code}: {e.read().decode()}")

stamp = now.strftime("%Y-%m-%d %H:%M")
for w in pick:
    w["push_count"] += 1
    w["last_pushed"] = stamp
json.dump(words, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
