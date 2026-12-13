# TOEIC 860 單字庫 + LINE 推播

- `toeic_wordbank.json`：單字庫（主檔），含推播次數與最後推播時間
- `push_line.py`：每次挑最久沒複習的 5 個字推播到 LINE，只發單字內容
- `.github/workflows/push.yml`：台灣時間 08/10/12/14/16/18 點自動執行
- Secrets 需要：`LINE_CHANNEL_ACCESS_TOKEN`、`LINE_USER_ID`
