"""帕克多益單字影片：每晚推播一集到第二個 LINE 官方帳號（群發給所有好友）
- 依播放清單順序，每天一集；進度存在 video/progress.json
- 每次先用 yt-dlp 抓最新播放清單（存到 video/playlist.json）；抓不到就用上次存的清單
- 只傳 YouTube 連結，不下載影片
環境變數：LINE_VIDEO_TOKEN（第二個官方帳號的 Channel access token）
用法：python push_video.py
"""
import json, os, subprocess, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

PLAYLIST = "PLOB7G19x6JpMvHItlEmwu58bXyQq_yZrt"
SEND_AT = (20, 0)                    # 台灣時間 20:00
LATE_LIMIT_HOUR = 22                 # 排程被 GitHub 延遲到 22 點後就跳過
TW = timezone(timedelta(hours=8))
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "video")
LIST_FILE = os.path.join(DIR, "playlist.json")
PROG_FILE = os.path.join(DIR, "progress.json")
DRY = os.environ.get("DRY_RUN") == "1"
SCHEDULED = os.environ.get("GITHUB_EVENT") == "schedule"


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except FileNotFoundError:
        return default


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def refresh_playlist():
    """抓播放清單（依清單順序）。失敗就回傳舊清單。"""
    old = load(LIST_FILE, [])
    try:
        out = subprocess.run(
            ["yt-dlp", "--flat-playlist", "-J",
             f"https://www.youtube.com/playlist?list={PLAYLIST}"],
            capture_output=True, text=True, timeout=180, check=True).stdout
        entries = [{"id": e["id"], "title": e.get("title") or ""}
                   for e in json.loads(out).get("entries") or [] if e.get("id")]
        if entries:
            save(LIST_FILE, entries)
            print(f"播放清單更新：{len(entries)} 部影片")
            return entries
    except Exception as e:                       # noqa: BLE001
        print(f"抓播放清單失敗，改用上次存的清單（{len(old)} 部）：{e}")
    return old


def broadcast(token, text):
    body = json.dumps({"messages": [{"type": "text", "text": text}]}).encode()
    req = urllib.request.Request(
        "https://api.line.me/v2/bot/message/broadcast", data=body, method="POST",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("LINE 回應", r.status)
    except urllib.error.HTTPError as e:
        sys.exit(f"LINE 推播失敗 {e.code}：{e.read().decode(errors='replace')}")


def main():
    token = os.environ.get("LINE_VIDEO_TOKEN", "").strip()
    if not DRY and not token:
        sys.exit("缺少 GitHub Secret：LINE_VIDEO_TOKEN（Settings → Secrets and variables → Actions 新增）")

    prog = load(PROG_FILE, {"next": 0, "last_sent": "", "round": 1})
    today = datetime.now(TW).date().isoformat()
    if SCHEDULED and prog.get("last_sent") == today:
        print("今天已推播過，跳過"); return

    videos = refresh_playlist()
    if not videos:
        sys.exit("沒有影片清單，無法推播")

    if SCHEDULED:
        now = datetime.now(TW)
        if now.hour >= LATE_LIMIT_HOUR:
            print(f"GitHub 排程延遲到 {now:%H:%M}，太晚了，今天跳過"); return
        target = now.replace(hour=SEND_AT[0], minute=SEND_AT[1], second=0, microsecond=0)
        wait = (target - now).total_seconds()
        if 0 < wait <= 30 * 60:                 # 提早到就等到 20:00 整再送
            print(f"等待 {int(wait)} 秒到 20:00"); time.sleep(wait)

    i = prog.get("next", 0)
    if i >= len(videos):                         # 全部播完 → 從第 1 集重新複習
        i = 0
        prog["round"] = prog.get("round", 1) + 1
    v = videos[i]
    rnd = f"（第 {prog['round']} 輪複習）" if prog.get("round", 1) > 1 else ""
    text = (f"🎬 帕克多益單字 第 {i + 1}/{len(videos)} 回{rnd}\n"
            f"{v['title']}\n\n"
            f"▶️ https://www.youtube.com/watch?v={v['id']}&list={PLAYLIST}\n\n"
            "每天 10 分鐘，一起衝多益 860！💪")
    print(text)
    if DRY:
        print("（DRY_RUN，沒有送出）"); return
    broadcast(token, text)
    prog.update(next=i + 1, last_sent=today, last_video=v["id"])
    save(PROG_FILE, prog)


if __name__ == "__main__":
    os.makedirs(DIR, exist_ok=True)
    main()
