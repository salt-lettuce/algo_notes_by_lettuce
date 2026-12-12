"""AtCoder の成績と問題データを取得して atcoder/data.js を作る.

使い方(リポジトリのルートで):
    py atcoder/update.py            新しいコンテスト・問題だけタグ付けする
    py atcoder/update.py --retag    全問題のタグを公式解説から付け直す
    py atcoder/update.py --no-tags  解説を取得しない(成績と難易度だけ更新)

取得元:
    成績       https://atcoder.jp/users/<USER>/history/json
    問題・難易度・提出  AtCoder Problems (kenkoooo.com)
    自動タグ   各問題の公式解説の本文をキーワードで判定
生成・更新するファイル:
    atcoder/data.js          ページが読むデータ
    atcoder/tags-auto.json   自動タグのキャッシュ(解説を取り直さないため)
    atcoder/<contest>/<問題>/index.html  自作解説ページの雛形(無いときだけ作る)
手で編集するファイル:
    atcoder/tags.json        {"abc487_d": ["ソート", "構築"]} のように書くと自動タグを上書き
"""
import gzip
import html
import json
import math
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

USER = "salt_lettuce"
# 改名前のアカウント名.AtCoder Problems は改名前の提出を古い名前のまま持っているので,ここに書くと合算する
OLD_USERS = ["umashio_lettuce"]
HERE = Path(__file__).resolve().parent
UA = "algo-notes-updater"
KENKOOO = "https://kenkoooo.com/atcoder/"
STUB_MARK = "<!-- 未記入: 解説を書いたらこの行を消す -->"

# タグ名, キーワード(正規表現), 最低出現回数
TAG_RULES = [
    ("全探索", [r"全探索", r"全列挙", r"総当たり"], 1),
    ("bit全探索", [r"bit ?全探索", r"ビット全探索"], 1),
    ("二分探索", [r"二分探索", r"にぶたん", r"bisect", r"lower_bound", r"upper_bound"], 1),
    ("三分探索", [r"三分探索"], 1),
    ("DP", [r"動的計画法", r"(?<![A-Za-z])DP(?![A-Za-z])", r"\bdp\s*[\[=]"], 1),
    ("bitDP", [r"bit ?DP", r"ビット ?DP", r"bitDP"], 1),
    ("桁DP", [r"桁 ?DP"], 1),
    ("木DP", [r"木 ?DP", r"全方位木"], 1),
    ("BFS", [r"幅優先探索", r"BFS"], 1),
    ("DFS", [r"深さ優先探索", r"DFS"], 1),
    ("ダイクストラ法", [r"ダイクストラ", r"Dijkstra"], 1),
    ("ワーシャルフロイド", [r"ワーシャル", r"Warshall"], 1),
    ("Union-Find", [r"Union[- ]?Find", r"(?<![A-Za-z])DSU(?![A-Za-z])", r"\bdsu\b", r"素集合"], 1),
    ("Segment Tree", [r"セグメント木", r"セグ木", r"segtree", r"Segment ?Tree"], 1),
    ("Fenwick Tree", [r"Fenwick", r"フェニック", r"(?<![A-Za-z])BIT(?![A-Za-z])"], 1),
    ("順序付き集合", [r"平衡二分", r"SortedList", r"SortedSet", r"multiset"], 1),
    ("優先度付きキュー", [r"優先度付き?キュー", r"heapq", r"priority_queue", r"ヒープ"], 1),
    ("累積和", [r"累積和", r"imos", r"いもす"], 1),
    ("尺取り法", [r"尺取り", r"しゃくとり", r"two pointers"], 1),
    ("座標圧縮", [r"座標圧縮"], 1),
    ("貪欲法", [r"貪欲"], 1),
    ("ソート", [r"ソート"], 2),
    ("グラフ", [r"グラフ"], 2),
    ("木", [r"根付き木", r"部分木", r"木上", r"LCA"], 1),
    ("最小全域木", [r"最小全域木", r"クラスカル", r"Kruskal", r"プリム法"], 1),
    ("トポロジカルソート", [r"トポロジカル"], 1),
    ("二部グラフ", [r"二部グラフ"], 1),
    ("最大流", [r"最大流", r"最小カット", r"(?<!オーバー)フロー", r"mf_graph", r"max_flow"], 1),
    ("整数論", [r"素数", r"約数", r"最大公約数", r"最小公倍数", r"素因数", r"エラトステネス", r"\bgcd\b", r"\blcm\b"], 1),
    ("組合せ", [r"二項係数", r"組合せ", r"組み合わせ", r"包除"], 1),
    ("mod", [r"998244353", r"1000000007", r"10\^9 ?\+ ?7", r"逆元", r"modint"], 1),
    ("確率・期待値", [r"期待値", r"確率"], 1),
    ("幾何", [r"幾何", r"外積", r"内積", r"偏角"], 1),
    ("ビット演算", [r"XOR", r"\bxor\b", r"排他的論理和", r"ビット演算"], 1),
    ("文字列", [r"回文", r"ローリングハッシュ", r"Z[- ]?algorithm", r"接尾辞配列", r"Suffix ?Array", r"KMP"], 1),
    ("ダブリング", [r"ダブリング"], 1),
    ("半分全列挙", [r"半分全列挙"], 1),
    ("行列累乗", [r"行列累乗", r"行列の累乗"], 1),
    ("ゲーム", [r"Grundy", r"grundy", r"必勝", r"必敗"], 1),
    ("平方分割", [r"平方分割", r"Mo's", r"Mo の"], 1),
    ("畳み込み", [r"畳み込み", r"FFT", r"NTT", r"convolution"], 1),
    ("シミュレーション", [r"シミュレーション", r"シミュレート"], 1),
    ("構築", [r"構築"], 1),
]
MAX_TAGS = 5

_last = {}


def fetch(url, wait=1.0):
    """同じホストへは wait 秒以上あけてアクセスする."""
    host = url.split("/")[2]
    gap = time.time() - _last.get(host, 0)
    if gap < wait:
        time.sleep(wait - gap)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            data = res.read()
            if res.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
    finally:
        _last[host] = time.time()
    return data.decode("utf-8")


def fetch_json(url):
    return json.loads(fetch(url))


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def clip_difficulty(d):
    """AtCoder Problems と同じく 400 未満は正の値に補正する."""
    if d is None:
        return None
    return round(d if d >= 400 else 400 / math.exp(1 - d / 400))


# ---- 自動タグ ----
def editorial_ids(contest, pid):
    page = fetch(f"https://atcoder.jp/contests/{contest}/tasks/{pid}/editorial?lang=ja")
    section = page.split('class="editorial-section"', 1)[1].split("</ul>", 1)[0]
    official, others = [], []
    for li in re.findall(r"<li(.*?)</li>", section, re.S):
        if "lang-other" in li:
            continue
        m = re.search(r'href="/contests/[^/]+/editorial/(\d+)"', li)
        if m:
            (official if ("公式" in li or "Official" in li) else others).append(m.group(1))
    return official[:2] or others[:1]


def editorial_text(contest, eid):
    page = fetch(f"https://atcoder.jp/contests/{contest}/editorial/{eid}?lang=ja")
    body = page.split('<hr class="mt-1">', 1)[-1].split('class="a2a_kit', 1)[0]
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


def detect_tags(text):
    scores = []
    for order, (tag, pats, need) in enumerate(TAG_RULES):
        n = sum(len(re.findall(p, text)) for p in pats)
        if n >= need:
            scores.append((-n, order, tag))
    top = sorted(scores)[:MAX_TAGS]
    return [tag for _, _, tag in sorted(top, key=lambda s: s[1])]


def auto_tags(contest, pid):
    ids = editorial_ids(contest, pid)
    if not ids:
        return None
    text = " ".join(editorial_text(contest, e) for e in ids)
    return {"tags": detect_tags(text), "editorials": ids}


# ---- 自作解説ページの雛形 ----
STUB = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Algorithm Notes</title>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono&family=Noto+Sans+JP:wght@400;700&display=swap" rel="stylesheet">
<link rel="icon" type="image/svg+xml" href="../../../assets/icon.svg">
<link rel="stylesheet" href="../../../assets/style.css">
</head>
<body data-root="../../../" data-path="atcoder/{contest}/{index}/" data-problem="{pid}">
{mark}

<h1>{title}</h1>
<div data-problem-info></div>

<h2>問題概要</h2>
<p>まだ書いていません.</p>

<h2>考察</h2>
<p>まだ書いていません.</p>

<h2>コード</h2>
<pre><code class="language-python"># まだ書いていません
</code></pre>

<script src="../../../assets/abc-data.js"></script>
<script src="../../../assets/nav-data.js"></script>
<script src="../../../assets/site.js"></script>
<script src="../../data.js"></script>
<script src="../../atcoder.js"></script>
</body>
</html>
"""


def problem_page(contest, index):
    return HERE / contest / index.lower() / "index.html"


def ensure_stub(contest, index, pid, title):
    path = problem_page(contest, index)
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(STUB.format(title=html.escape(title), contest=contest, index=index.lower(),
                                pid=pid, mark=STUB_MARK), encoding="utf-8")
    return True


def is_written(contest, index):
    path = problem_page(contest, index)
    return path.exists() and STUB_MARK not in path.read_text(encoding="utf-8")


# ---- 本体 ----
def fetch_submissions(user):
    subs, since = [], 0
    while True:
        batch = fetch_json(f"{KENKOOO}atcoder-api/v3/user/submissions?user={user}&from_second={since}")
        subs += batch
        if len(batch) < 500:
            return subs
        since = max(s["epoch_second"] for s in batch) + 1


def main():
    args = set(sys.argv[1:])
    print("成績を取得中...")
    history = fetch_json(f"https://atcoder.jp/users/{USER}/history/json")
    print("問題データを取得中...")
    contest_problem = fetch_json(KENKOOO + "resources/contest-problem.json")
    problems = {p["id"]: p for p in fetch_json(KENKOOO + "resources/merged-problems.json")}
    models = fetch_json(KENKOOO + "resources/problem-models.json")
    print("提出を取得中...")
    subs = [s for u in [USER] + OLD_USERS for s in fetch_submissions(u)]
    acs = [s for s in subs if s["result"] == "AC"]

    by_contest = {}
    for cp in contest_problem:
        by_contest.setdefault(cp["contest_id"], []).append(cp)

    auto_path, manual_path = HERE / "tags-auto.json", HERE / "tags.json"
    auto = {} if "--retag" in args else load_json(auto_path, {})
    manual = load_json(manual_path, {})
    if not manual_path.exists():
        save_json(manual_path, {})

    contests, stubs = [], 0
    for h in history:
        cid = h["ContestScreenName"].split(".")[0]
        start = datetime.fromisoformat(h["StartTime"]).timestamp()
        end = datetime.fromisoformat(h["EndTime"]).timestamp()
        cps = sorted(by_contest.get(cid, []), key=lambda c: (len(c["problem_index"]), c["problem_index"]))
        # AtCoder Problems は提出を取りこぼすことがある.Rated なのにコンテスト中の提出が
        # 1件も無ければ取りこぼしとみなし,得点を不明(None)にする
        known = not h["IsRated"] or any(
            s["contest_id"] == cid and start <= s["epoch_second"] < end for s in subs)
        rows, score = [], 0
        for cp in cps:
            pid, idx = cp["problem_id"], cp["problem_index"]
            info = problems.get(pid, {})
            tried = any(s["problem_id"] == pid for s in subs)
            mine = [s for s in acs if s["problem_id"] == pid]
            in_contest = [s for s in mine if start <= s["epoch_second"] < end]
            if in_contest:
                score += max(s["point"] for s in in_contest)
            model = models.get(pid, {})
            if pid not in auto and "--no-tags" not in args:
                print(f"  解説からタグ付け: {pid}")
                try:
                    found = auto_tags(cid, pid)
                except Exception as e:  # 解説ページの形式が違うときなど
                    print(f"    失敗: {e}")
                    found = None
                if found is not None:
                    auto[pid] = found
                    save_json(auto_path, auto)
            name = info.get("name", pid)
            # tools/abc_tool.py で記録したコンテストは abc/<contest>/ に解説があるので雛形を作らない
            if not (HERE.parent / "abc" / cid / "index.html").exists():
                stubs += ensure_stub(cid, idx, pid, f"{cid.upper()} {idx} - {name}")
            rows.append({
                "id": pid,
                "index": idx,
                "name": name,
                "point": info.get("point"),
                "diff": clip_difficulty(model.get("difficulty")),
                "exp": bool(model.get("is_experimental")),
                # ac: コンテスト中にAC, late: コンテスト後にAC, wa: 提出したがACなし
                "status": ("ac" if in_contest else "late" if mine else "wa" if tried
                           else "" if known else "unknown"),
                "tags": manual.get(pid, auto.get(pid, {}).get("tags", [])),
                "written": is_written(cid, idx),
            })
        contests.append({
            "id": cid,
            "name": h["ContestName"],
            "start": h["StartTime"][:10],
            "rated": h["IsRated"],
            "place": h["Place"],
            "perf": h["Performance"] if h["IsRated"] else None,
            "oldRating": h["OldRating"],
            "newRating": h["NewRating"],
            "score": round(score) if known else None,
            "problems": rows,
        })

    contests.sort(key=lambda c: c["start"], reverse=True)
    data = {
        "user": USER,
        "updated": datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M"),
        "contests": contests,
    }
    lines = ",\n".join(json.dumps(c, ensure_ascii=False) for c in contests)
    head = json.dumps({k: v for k, v in data.items() if k != "contests"}, ensure_ascii=False)[:-1]
    (HERE / "data.js").write_text(
        "// atcoder/update.py が生成するファイル.手で編集しない.\n"
        f"window.ATCODER_DATA = {head}, \"contests\": [\n{lines}\n]}};\n", encoding="utf-8")
    print(f"完了: コンテスト {len(contests)} 件,新しい解説ページ雛形 {stubs} 件")


if __name__ == "__main__":
    main()
