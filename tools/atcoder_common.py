"""AtCoder / AtCoder Problems からの取得まわりの共通部品(標準ライブラリのみ).

tools/abc_tool.py(コンテストの記録)と tools/atcoder_table.py(成績表)の両方が使う.
"""
import gzip
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "tools" / "abc_config.json"  # {"user": 今の名前, "old_users": [改名前の名前, ...]}
JST = timezone(timedelta(hours=9))
UA = "algo-notes-abc-tool/1.0"
KENKOOO = "https://kenkoooo.com/atcoder/"

# 問題ごとの結果.assets/abc-data.js と atcoder/data.js で同じ値を使う
#   ac: コンテスト中に正解 / upsolved: コンテスト後に正解 / wa: 提出したが不正解 / none: 未提出
STATUSES = ("ac", "upsolved", "wa", "none")


class ToolError(Exception):
    pass


# ---------------------------------------------------------------- HTTP

_last_request = [0.0]


def get(url):
    """URL を取得して (本文, 最終URL) を返す.サーバーに優しく,1秒以上あけてアクセスする."""
    wait = 1.0 - (time.time() - _last_request[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return body.decode("utf-8"), r.geturl()
    finally:
        _last_request[0] = time.time()


def get_json(url):
    return json.loads(get(url)[0])


# ---------------------------------------------------------------- 設定

def load_config():
    if CONFIG.exists():
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    return {}


def save_config(cfg):
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def config_user():
    user = load_config().get("user")
    if not user:
        raise ToolError("tools/abc_config.json に AtCoder のユーザー名(\"user\")がありません")
    return user


def all_users():
    """今の名前と改名前の名前.AtCoder Problems は改名前の提出を古い名前のまま持っている."""
    cfg = load_config()
    return [config_user()] + list(cfg.get("old_users", []))


# ---------------------------------------------------------------- 取得

def fetch_history(user):
    """AtCoder の参加履歴(順位・パフォーマンス・レート).改名しても今の名前で全部取れる."""
    return get_json(f"https://atcoder.jp/users/{urllib.parse.quote(user)}/history/json")


def fetch_submissions(user, from_second=0):
    """AtCoder Problems の API から from_second 以降の提出を取得する."""
    out, seen = [], set()
    while True:
        q = urllib.parse.urlencode({"user": user, "from_second": from_second})
        batch = get_json(f"{KENKOOO}atcoder-api/v3/user/submissions?{q}")
        for s in batch:
            if s["id"] not in seen:
                seen.add(s["id"])
                out.append(s)
        if len(batch) < 500:
            return out
        from_second = max(s["epoch_second"] for s in batch) + 1


def clip_difficulty(d):
    """AtCoder Problems と同じ補正(400 未満は 0 に近づくように潰す)."""
    if d is None:
        return None
    return round(d if d >= 400 else 400 / math.exp(1.0 - d / 400))


def fetch_difficulties():
    """AtCoder Problems の推定難易度 {task: (difficulty, 試験的か)}.コンテスト直後はまだ無いことがある."""
    try:
        models = get_json(KENKOOO + "resources/problem-models.json")
    except urllib.error.URLError:
        print("  ! 難易度を取得できませんでした")
        return {}
    return {k: (clip_difficulty(v.get("difficulty")), bool(v.get("is_experimental")))
            for k, v in models.items()}


def fetch_editorials(cid):
    """問題ごとの公式解説(ユーザ解説を除く)の ID {task: [id, ...]}."""
    try:
        page, _ = get(f"https://atcoder.jp/contests/{cid}/editorial?lang=ja")
    except urllib.error.HTTPError:
        return {}
    res = {}
    for block in page.split("<h3>")[1:]:
        m = re.search(r'href="/contests/%s/tasks/([^"]+)"' % re.escape(cid), block)
        if m:
            res[m.group(1)] = [int(x) for x in re.findall(
                r'<a href="/contests/%s/editorial/(\d+)"[^>]*>解説</a>' % re.escape(cid), block)]
    return res


def summarize(subs, task, start, end):
    """1問分の提出から正誤・時間・誤答数などを求める.start, end はコンテストの開始・終了(UNIX 秒)."""
    mine = sorted((s for s in subs if s["problem_id"] == task), key=lambda s: s["id"])
    during = [s for s in mine if start <= s["epoch_second"] < end]
    after_ac = [s for s in mine if s["epoch_second"] >= end and s["result"] == "AC"]
    acs = [s for s in during if s["result"] == "AC"]
    p = {"status": "none", "verdict": None, "time": None, "penalty": 0, "point": 0,
         "submission": None, "language": None, "upsolve_submission": None}
    if acs:
        first = acs[0]
        final = acs[-1]  # AC したコードのうち最後のもの
        p.update(status="ac", verdict="AC", time=first["epoch_second"] - start,
                 penalty=sum(1 for s in during if s["id"] < first["id"] and s["result"] not in ("AC", "CE")),
                 point=int(first["point"]))
    elif during:
        final = during[-1]
        p.update(status="upsolved" if after_ac else "wa", verdict=final["result"],
                 penalty=sum(1 for s in during if s["result"] != "CE"))
    else:
        final = None
        if after_ac:
            p["status"] = "upsolved"
        elif mine:
            p["status"] = "wa"  # コンテスト後に出したが通っていない
    if final:
        p.update(submission=final["id"], language=final["language"], length=final.get("length"))
    if p["status"] == "upsolved" and after_ac:
        p["upsolve_submission"] = after_ac[0]["id"]
    return p
