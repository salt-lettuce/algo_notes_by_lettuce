#!/usr/bin/env python3
"""AtCoder の成績表 atcoder/data.js を作る(標準ライブラリのみ).

  python tools/atcoder_table.py            新しいコンテスト・問題だけタグ付けして更新する
  python tools/atcoder_table.py --retag    全問題のタグを公式解説から付け直す
  python tools/atcoder_table.py --no-tags  解説を取得しない(成績・正誤・難易度だけ更新)

tools/abc_tool.py fetch の最後にも自動で実行される.

取得元:
  成績(順位・パフォーマンス・レート)  AtCoder の参加履歴
  問題名・配点・難易度・提出           AtCoder Problems(tools/abc_config.json の user と old_users の提出を合算)
  自動タグ                             各問題の公式解説の本文をキーワードで判定
作るファイル:
  atcoder/data.js            ページが読むデータ
  atcoder/tags-auto.json     自動タグのキャッシュ(解説を取り直さないため)
  atcoder/<contest>/<問題>/   自作解説の雛形(abc/<contest>/ に記録したコンテストは作らない)
手で編集するファイル:
  atcoder/tags.json          {"abc487_d": ["ソート", "構築"]} のように書くと自動タグを置き換える
"""
import argparse
import html
import json
import re
import shutil
import sys
import urllib.error
from datetime import datetime

from atcoder_common import (JST, KENKOOO, ROOT, all_users, apply_standings, config_user, fetch_difficulties,
                            fetch_editorials, fetch_history, fetch_submissions, get, get_json, load_standings,
                            standings_difficulties, standings_row, summarize)

OUT = ROOT / "atcoder"
RECORDS = ROOT / "abc"  # tools/abc_tool.py で記録したコンテストのページ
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


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- 自動タグ

def editorial_text(cid, eid):
    page, _ = get(f"https://atcoder.jp/contests/{cid}/editorial/{eid}?lang=ja")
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


def tag_contest(cid, tasks, auto):
    """まだタグの無い問題に,公式解説(最大2つ)から自動タグを付ける.解説がまだ無い問題は次回に回す."""
    todo = [t for t in tasks if t not in auto]
    if not todo:
        return
    editorials = fetch_editorials(cid)
    for task in todo:
        ids = editorials.get(task, [])[:2]
        if not ids:
            continue
        print(f"  解説からタグ付け: {task}")
        try:
            text = " ".join(editorial_text(cid, e) for e in ids)
        except urllib.error.URLError as e:
            print(f"    ! 取得できませんでした: {e}")
            continue
        auto[task] = {"tags": detect_tags(text), "editorials": ids}


# ---------------------------------------------------------------- 自作解説の雛形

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
<body data-root="../../../" data-path="atcoder/{contest}/{index}/" data-problem="{task}">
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
<script src="../../data.js"></script>
<script src="../../../assets/nav-data.js"></script>
<script src="../../../assets/site.js"></script>
</body>
</html>
"""


def stub_path(cid, index):
    return OUT / cid / index.lower() / "index.html"


def is_stub(path):
    return path.exists() and STUB_MARK in path.read_text(encoding="utf-8")


def sync_stubs(cid, problems):
    """雛形を作る.雛形のままのページはテンプレートから作り直す(書いたページには触らない).
    abc/<contest>/ に記録したコンテストは,そちらに解説があるので雛形を消す.
    戻り値: 作った雛形の数"""
    made = 0
    recorded = (RECORDS / cid / "index.html").exists()
    for p in problems:
        path = stub_path(cid, p["index"])
        if recorded:
            if is_stub(path):
                shutil.rmtree(path.parent)
            continue
        if path.exists() and not is_stub(path):
            continue
        made += not path.exists()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(STUB.format(title=html.escape(f"{cid.upper()} {p['index']} - {p['name']}"),
                                    contest=cid, index=p["index"].lower(), task=p["id"], mark=STUB_MARK),
                        encoding="utf-8", newline="\n")
    if recorded and (OUT / cid).is_dir() and not any((OUT / cid).iterdir()):
        (OUT / cid).rmdir()
    return made


# ---------------------------------------------------------------- 本体

STATUS_NOTE = "ac(コンテスト中に正解) / upsolved(後で正解) / wa(不正解) / none(未提出) / unknown(提出データなし)"


def update(tags=True, retag=False):
    user = config_user()
    print("成績を取得中...")
    history = fetch_history(user)
    print("問題データを取得中...")
    contest_problem = get_json(KENKOOO + "resources/contest-problem.json")
    problems = {p["id"]: p for p in get_json(KENKOOO + "resources/merged-problems.json")}
    diffs = fetch_difficulties()
    users = all_users()
    print(f"提出を取得中({', '.join(users)})...")
    subs = [s for u in users for s in fetch_submissions(u)]

    by_contest = {}
    for cp in contest_problem:
        by_contest.setdefault(cp["contest_id"], []).append(cp)

    auto_path, manual_path = OUT / "tags-auto.json", OUT / "tags.json"
    auto = {} if retag else load_json(auto_path, {})
    manual = load_json(manual_path, {})
    if not manual_path.exists():
        save_json(manual_path, {})

    contests, made = [], 0
    for h in history:
        cid = h["ContestScreenName"].split(".")[0]
        start = int(datetime.fromisoformat(h["StartTime"]).timestamp())
        end = int(datetime.fromisoformat(h["EndTime"]).timestamp())
        cps = sorted(by_contest.get(cid, []), key=lambda c: (len(c["problem_index"]), c["problem_index"]))
        # 解答用フォルダに順位表を保存してあれば,AtCoder Problems に反映される前でも
        # 問題の一覧・難易度・自分のコンテスト中の結果が分かる
        st = load_standings(cid)
        my_row, cdiffs, names, points = None, diffs, {}, {}
        if st:
            my_row = standings_row(st, users)
            cdiffs = {**diffs, **standings_difficulties(st)}
            for t in st["TaskInfo"]:
                names[t["TaskScreenName"]] = t["TaskName"]
                points[t["TaskScreenName"]] = max(
                    (r["TaskResults"].get(t["TaskScreenName"], {}).get("Score", 0) for r in st["StandingsData"]),
                    default=0) // 100 or None
            if not cps:
                cps = [{"problem_id": t["TaskScreenName"], "problem_index": t["Assignment"]} for t in st["TaskInfo"]]
        if tags:
            tag_contest(cid, [cp["problem_id"] for cp in cps], auto)
            save_json(auto_path, auto)
        # AtCoder Problems は提出を取りこぼすことがある.Rated なのにコンテスト中の提出が
        # 1件も無ければ取りこぼしとみなし,得点と正誤を不明にする
        known = not h["IsRated"] or my_row is not None or any(
            s["contest_id"] == cid and start <= s["epoch_second"] < end for s in subs)
        rows, score = [], 0
        for cp in cps:
            task, info = cp["problem_id"], problems.get(cp["problem_id"], {})
            res = summarize(subs, task, start, end)
            if my_row is not None:
                apply_standings(res, my_row.get(task))
            diff, exp = cdiffs.get(task, (None, False))
            if res["status"] == "ac":
                score += res["point"]
            rows.append({
                "id": task, "index": cp["problem_index"], "name": info.get("name") or names.get(task, task),
                "point": info.get("point") or points.get(task), "diff": diff, "exp": exp,
                "status": res["status"] if known or res["status"] != "none" else "unknown",
                "tags": manual.get(task, auto.get(task, {}).get("tags", [])),
                "written": stub_path(cid, cp["problem_index"]).exists()
                           and not is_stub(stub_path(cid, cp["problem_index"])),
            })
        made += sync_stubs(cid, rows)
        contests.append({
            "id": cid, "name": h["ContestName"], "start": h["StartTime"][:10],
            "rated": h["IsRated"], "place": h["Place"],
            "perf": h["Performance"] if h["IsRated"] else None,
            "oldRating": h["OldRating"], "newRating": h["NewRating"],
            "score": score if known else None,
            "problems": rows,
        })

    contests.sort(key=lambda c: c["start"], reverse=True)
    head = json.dumps({"user": user, "updated": datetime.now(JST).strftime("%Y-%m-%d %H:%M")},
                      ensure_ascii=False)[:-1]
    lines = ",\n".join(json.dumps(c, ensure_ascii=False) for c in contests)
    (OUT / "data.js").write_text(
        "// tools/atcoder_table.py が生成するファイル.手で編集しない.\n"
        f"// status: {STATUS_NOTE}\n"
        f"window.ATCODER_DATA = {head}, \"contests\": [\n{lines}\n]}};\n", encoding="utf-8", newline="\n")
    print(f"成績表を更新しました: コンテスト {len(contests)} 件,新しい解説ページ雛形 {made} 件")


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="AtCoder の成績表 atcoder/data.js を作る")
    ap.add_argument("--retag", action="store_true", help="全問題のタグを公式解説から付け直す")
    ap.add_argument("--no-tags", action="store_true", help="解説を取得しない")
    args = ap.parse_args()
    update(tags=not args.no_tags, retag=args.retag)


if __name__ == "__main__":
    main()
