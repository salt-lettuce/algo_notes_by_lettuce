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
LOCAL_CONFIG = ROOT / "tools" / "abc_local.json"  # この PC だけの設定(git に入れない).{"code_root": 解答用フォルダ}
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


def load_local():
    if LOCAL_CONFIG.exists():
        return json.loads(LOCAL_CONFIG.read_text(encoding="utf-8"))
    return {}


def code_root():
    """解答用フォルダの親(例: G:/マイドライブ/02AtCoder/00_ABC_Contest).未設定なら None."""
    r = load_local().get("code_root")
    return Path(r).expanduser() if r else None


def contest_dir_name(cid):
    return "ABC" + cid[3:]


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


# ---------------------------------------------------------------- 順位表(手で保存したもの)
#
# AtCoder の順位表 contests/<cid>/standings/json はログインしないと読めないので,
# ブラウザで保存したファイルを解答用フォルダ ABC487/ に置いてもらう(ファイル名は standings.json か 487.json).
# あると,コンテスト直後でも難易度と自分のコンテスト中の結果が分かる.

_standings_cache = {}


def load_standings(cid):
    """解答用フォルダにある順位表 JSON を読む.無ければ None."""
    if cid in _standings_cache:
        return _standings_cache[cid]
    st, root = None, code_root()
    if root:
        d = root / contest_dir_name(cid)
        for name in ("standings.json", f"{cid[3:]}.json", f"{cid}.json"):
            f = d / name
            if f.is_file():
                try:
                    data = json.loads(f.read_text(encoding="utf-8-sig"))
                except ValueError:
                    print(f"  ! {f} が JSON として読めません")
                    continue
                if isinstance(data, dict) and "StandingsData" in data:
                    st = data
                    break
    _standings_cache[cid] = st
    return st


def _raw_rating(rating, competitions):
    """表示レートから内部レートに戻す(参加回数が少ない人の補正と,400 未満の圧縮を外す)."""
    if rating <= 400:
        rating = 400 * (1 - math.log(400 / rating))
    return rating + (math.sqrt(1 - 0.81 ** competitions) / (1 - 0.9 ** competitions) - 1) / (math.sqrt(19) - 1) * 1200


def standings_difficulties(st):
    """順位表から難易度を推定する {task: (difficulty, 試験的か)}.AtCoder Problems と同じ方法.

    内部レート r の人が解く確率を 1 / (1 + 6^((d - r) / 400)) とし,
    全員の確率の和が実際の AC 人数に一致する d を二分探索で求める.
    """
    rows = [r for r in st["StandingsData"] if r["Competitions"] > 0 and r["OldRating"] > 0]
    res = {}
    for t in st["TaskInfo"]:
        task = t["TaskScreenName"]
        max_score = max((r["TaskResults"].get(task, {}).get("Score", 0) for r in st["StandingsData"]), default=0)
        if max_score == 0:
            continue
        # ABC の A, B は上位の人が飛ばすことがあるので Rated の人だけで見る
        easy = task.startswith("abc") and task[-1] in "ab" and int(task[3:6]) >= 42
        users = [r for r in rows if r["TotalResult"]["Count"] > 0 and (r["IsRated"] or not easy)]
        if len(users) < 40:
            continue
        xs = [_raw_rating(r["OldRating"], r["Competitions"]) for r in users]
        accepts = sum(1 for r in users if (x := r["TaskResults"].get(task))
                      and x["Status"] == 1 and x["Score"] == max_score)
        if accepts in (0, len(users)):
            continue
        lb, ub = -10000, 10000
        while ub - lb > 1:
            m = (lb + ub) // 2
            if sum(1 / (1 + 6 ** ((m - x) / 400)) for x in xs) < accepts:
                ub = m
            else:
                lb = m
        if lb <= 6000:
            res[task] = (clip_difficulty(lb), False)
    return res


def standings_row(st, users):
    """順位表の自分の行の問題ごとの結果 {task: TaskResult}.参加していなければ None."""
    for r in st["StandingsData"]:
        if r["UserScreenName"] in users:
            return r["TaskResults"]
    return None


def apply_standings(p, tr):
    """summarize() の結果を,順位表の自分の結果(1問分)でコンテスト中の分だけ上書きする."""
    if not tr or not tr.get("Count"):
        return
    if tr["Status"] == 1 and tr["Score"] > 0:
        p.update(status="ac", verdict="AC", time=tr["Elapsed"] // 10 ** 9,
                 penalty=tr["Penalty"], point=tr["Score"] // 100)
        if p.get("submission") is None and tr.get("SubmissionID"):
            p["submission"] = tr["SubmissionID"]
    else:
        if p["status"] not in ("upsolved", "wa"):
            p["status"] = "wa"
        p["penalty"] = tr.get("Failure", p["penalty"])
