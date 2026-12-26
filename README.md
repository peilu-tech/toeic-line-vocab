# TOEIC 860 單字庫 + LINE 推播

- `toeic_wordbank.json`：單字庫主檔（目標 7000 字），含複習輪數 `stage` 與下次複習日 `next_review`
- `kk.py`：用 CMU 發音字典自動產生 KK 音標（需 `pip install cmudict`）
- `toeic_wordbank.xlsx`：同內容的表格版（由 add_words.py 產生）
- `push_line.py`：每次推播 10 字＝6 新字＋4 到期複習（完整例句），另附最多 15 個「快速複習」
  - 間隔複習：1 → 3 → 7 → 14 → 30 → 60 天
  - 待複習超過 80 個時，新字減為 3 個
- 帕克多益影片單字（`batches/2026-12-26_parker.tsv`，情境「帕克多益/課號 主題」）：每 3 個新字固定出 1 個
- `add_words.py batches/xxx.tsv`：把新批次併入單字庫（重複自動略過）
- `batches/`：每批新增的單字（例句皆為原創）
- `.github/workflows/push.yml`：由 cron-job.org 於台灣時間 08/10/12/14/16/18 點 05 分以 repository_dispatch (push-words) 觸發
- Secrets：`LINE_CHANNEL_ACCESS_TOKEN`、`LINE_USER_ID`
