# TOEIC 860 單字庫 + LINE 推播

- `toeic_wordbank.json`：單字庫主檔（目標 7000 字），含複習輪數 `stage` 與下次複習日 `next_review`
- `kk.py`：用 CMU 發音字典自動產生 KK 音標（需 `pip install cmudict`）
- `toeic_wordbank.xlsx`：同內容的表格版（由 add_words.py 產生）
- `push_line.py`：每次推播 10 字＝6 新字＋4 到期複習（完整例句），另附最多 15 個「快速複習」
  - 間隔複習：1 → 3 → 7 → 14 → 30 → 60 天
  - 待複習超過 80 個時，新字減為 3 個
- `add_words.py batches/xxx.tsv`：把新批次併入單字庫（重複自動略過）
- `batches/`：每批新增的單字（例句皆為原創）
- `.github/workflows/push.yml`：台灣時間 08/10/12/14/16/18 點自動推播
- Secrets：`LINE_CHANNEL_ACCESS_TOKEN`、`LINE_USER_ID`

## 帕克多益單字影片（第二個官方帳號）
- `push_video.py` + `.github/workflows/video.yml`：每晚台灣時間 20:00 群發一集到第二個 LINE 官方帳號（所有好友都收得到）
- 依播放清單順序；`video/playlist.json` 是清單快取，`video/progress.json` 記錄下一集
- 只傳 YouTube 連結，不下載影片
- Secret：`LINE_VIDEO_TOKEN`（第二個官方帳號的 Channel access token）
