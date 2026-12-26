"""把 batches/*.tsv 的新字併入 toeic_wordbank.json（英文重複的跳過），並重建 xlsx。
用法：python add_words.py batches/xxxx.tsv [...]"""
import csv, json, sys
from kk import kk
from datetime import datetime, timezone, timedelta
from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo

DB = "toeic_wordbank.json"
words = json.load(open(DB, encoding="utf-8"))
seen = {w["english"].lower() for w in words}
today = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
added = 0
for f in sys.argv[1:]:
    for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"):
        e = r["english"].strip()
        g = (r.get("group") or "").strip()      # 同義字組：同組的字整組一起推播
        if e and e.lower() in seen:
            if g:                                # 已有的字也可加入同義字組
                for w in words:
                    if w["english"].lower() == e.lower():
                        w["group"] = g
            continue
        if not e:
            continue
        seen.add(e.lower())
        words.append(dict(id=max(w["id"] for w in words) + 1, english=e, chinese=r["chinese"].strip(),
                          example=r["example"].strip(), example_zh=r["example_zh"].strip(),
                          topic=r["topic"].strip(), opposite=r.get("opposite", "").strip(),
                          date_added=today, source=f.split("/")[-1], push_count=0, last_pushed="",
                          stage=0, next_review="", **({"group": g} if g else {})))
        added += 1
for w in words:                       # 補 KK 音標（已有的不覆蓋）
    if not w.get("kk"):
        w["kk"] = kk(w["english"])
json.dump(words, open(DB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

hdr = ["ID", "英文", "KK音標", "中文", "例句", "例句中譯", "多益情境", "相關詞", "加入日期", "來源", "推播次數", "最後推播", "複習輪數", "下次複習", "同義字組"]
keys = ["id", "english", "kk", "chinese", "example", "example_zh", "topic", "opposite", "date_added", "source", "push_count", "last_pushed", "stage", "next_review", "group"]
wb = Workbook(); ws = wb.active; ws.title = "單字庫"; ws.append(hdr)
for w in words:
    ws.append([w.get(k, "") for k in keys])
for i, wd in enumerate([6, 18, 20, 22, 60, 40, 14, 14, 12, 22, 9, 16, 9, 12, 20]):
    ws.column_dimensions[chr(65 + i)].width = wd
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")
t = Table(displayName="WordBank", ref=f"A1:N{len(words) + 1}")
t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
ws.add_table(t); ws.freeze_panes = "B2"
s = wb.create_sheet("統計")
s.append(["總數", "=COUNTA(單字庫!B2:B100000)"]); s.append(["目標", 7000])
s.append(["完成率", "=B1/B2"]); s["B3"].number_format = "0.00%"
s.append(["已學", '=COUNTIF(單字庫!M2:M100000,">0")'])
wb.save("toeic_wordbank.xlsx")
print(f"added {added}, total {len(words)}")
