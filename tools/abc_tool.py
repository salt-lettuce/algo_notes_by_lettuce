#!/usr/bin/env python3
"""AtCoder ABC の記録ツール(標準ライブラリのみ).

  python tools/abc_tool.py fetch 487              提出状況とコードを取得し,記録とページを作る/更新する
  python tools/abc_tool.py fetch 487 --code-dir ~/atcoder/abc487
                                             コードを手元のファイル(A.py, a/main.py など)から読む
  python tools/abc_tool.py set 487 C=wa D=upsolved   正誤を手で直す
  python tools/abc_tool.py set 487 --writeup done    解説を書き終えた印を付ける
  python tools/abc_tool.py test 487 C sol.py      サンプルケースでコードを試す
  python tools/abc_tool.py difficulty            記録済みの全コンテストの難易度を更新する
  python tools/abc_tool.py prepare 488           解答用フォルダ ABC488/A.py〜G.py をテンプレートから作る

詳しくは README.md の「AtCoder ABC の記録」を参照.
"""
import argparse
import gzip
import html
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_JS = ROOT / "assets" / "abc-data.js"
CONFIG = ROOT / "tools" / "abc_config.json"
LOCAL_CONFIG = ROOT / "tools" / "abc_local.json"  # この PC だけの設定(git に入れない).code_root など
CACHE = ROOT / "tools" / ".cache"
JST = timezone(timedelta(hours=9))
UA = "algo-notes-abc-tool/1.0"
EXPLAIN_UPTO = "E"  # この問題までの未正答問題には解説を書く
STATUSES = ("ac", "upsolved", "wa", "none")

DATA_HEADER = """\
// AtCoder ABC の記録.tools/abc_tool.py が書き換える(手で直すときは JSON の書式を崩さないこと).
// status: "ac"(コンテスト中に正解) / "upsolved"(コンテスト後に正解) / "wa"(提出したが不正解) / "none"(未提出)
// time: 最初の AC までの経過秒数, penalty: AC までの誤答数, difficulty: AtCoder Problems の推定難易度, writeup: "todo"(解説が未記入) / "done"
"""


class ToolError(Exception):
    pass


# ---------------------------------------------------------------- HTTP

_last_request = [0.0]


def get(url):
    """URL を取得して (本文, 最終URL) を返す.サーバーに優しく,1秒以上あけてアクセスする."""
    wait = 1.0 - (time.time() - _last_request[0])
    if wait > 0:
        time.sleep(wait)
    headers = {"User-Agent": UA, "Accept-Encoding": "gzip"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return body.decode("utf-8"), r.geturl()
    finally:
        _last_request[0] = time.time()


# ---------------------------------------------------------------- 設定・データ

def contest_id(s):
    m = re.fullmatch(r"(?i)(?:abc)?\s*(\d+)", s.strip())
    if not m:
        raise ToolError(f"コンテスト番号が読めません: {s}(例: 487 / abc487)")
    return f"abc{int(m.group(1)):03d}"


def load_config():
    if CONFIG.exists():
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    return {}


def load_local():
    if LOCAL_CONFIG.exists():
        return json.loads(LOCAL_CONFIG.read_text(encoding="utf-8"))
    return {}


def code_root():
    """解答用フォルダの親(例: D:/AtCoder/ABC).未設定なら None."""
    r = load_local().get("code_root")
    return Path(r).expanduser() if r else None


def contest_dir_name(cid):
    return "ABC" + cid[3:]


def save_config(cfg):
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def load_data():
    if not DATA_JS.exists():
        return []
    text = DATA_JS.read_text(encoding="utf-8")
    m = re.search(r"window\.ABC_DATA\s*=\s*(\[.*\])\s*;?\s*$", text, re.S)
    if not m:
        raise ToolError(f"{DATA_JS} の形式が読めません")
    return json.loads(m.group(1))


def save_data(data):
    data.sort(key=lambda c: c["number"], reverse=True)
    body = json.dumps(data, ensure_ascii=False, indent=1)
    DATA_JS.write_text(DATA_HEADER + "window.ABC_DATA = " + body + ";\n", encoding="utf-8", newline="\n")


def find_entry(data, cid):
    for c in data:
        if c["id"] == cid:
            return c
    return None


# ---------------------------------------------------------------- AtCoder から取得

def fetch_contest(cid):
    page, _ = get(f"https://atcoder.jp/contests/{cid}?lang=ja")
    times = re.findall(r"<time class='fixtime fixtime-full'>([^<]+)</time>", page)
    if len(times) < 2:
        raise ToolError(f"{cid} の開始・終了時刻が読めません")
    start, end = (datetime.strptime(t, "%Y-%m-%d %H:%M:%S%z") for t in times[:2])
    m = re.search(r"<title>(.*?)</title>", page, re.S)
    title = html.unescape(m.group(1)).replace(" - AtCoder", "").strip() if m else cid.upper()
    return {"title": title, "start": start, "end": end}


def fetch_tasks(cid):
    page, _ = get(f"https://atcoder.jp/contests/{cid}/tasks?lang=ja")
    rows = re.findall(
        r'<td class="text-center no-break"><a href="/contests/%s/tasks/([^"]+)">([^<]+)</a></td>\s*'
        r'<td><a href="[^"]+">([^<]+)</a></td>' % re.escape(cid), page)
    if not rows:
        raise ToolError(f"{cid} の問題一覧が読めません")
    return [{"task": t, "index": html.unescape(i).strip(), "name": html.unescape(n).strip()} for t, i, n in rows]


def fetch_editorials(cid):
    """問題ごとの公式解説(ユーザ解説を除く)の ID を返す."""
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


def fetch_submissions(user, from_second):
    """AtCoder Problems の API から from_second 以降の提出を取得する."""
    out, seen = [], set()
    for _ in range(20):
        q = urllib.parse.urlencode({"user": user, "from_second": from_second})
        body, _ = get(f"https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions?{q}")
        batch = json.loads(body)
        for s in batch:
            if s["id"] not in seen:
                seen.add(s["id"])
                out.append(s)
        if len(batch) < 500:
            break
        from_second = max(s["epoch_second"] for s in batch) + 1
    return out


def clip_difficulty(d):
    """AtCoder Problems と同じ補正(400 未満は 0 に近づくように潰す)."""
    if d is None:
        return None
    import math
    return round(d if d >= 400 else 400 / math.exp(1.0 - d / 400))


def fetch_difficulties():
    """AtCoder Problems の推定難易度 {task: (difficulty, 試験的か)}.コンテスト直後はまだ無いことがある."""
    try:
        body, _ = get("https://kenkoooo.com/atcoder/resources/problem-models.json")
    except urllib.error.URLError:
        print("  ! 難易度を取得できませんでした")
        return {}
    return {k: (clip_difficulty(v.get("difficulty")), bool(v.get("is_experimental")))
            for k, v in json.loads(body).items()}


def apply_difficulty(p, diffs):
    d, exp = diffs.get(p["task"], (None, False))
    p["difficulty"] = d
    p["experimental"] = exp


def fetch_result(user, cid):
    try:
        body, _ = get(f"https://atcoder.jp/users/{urllib.parse.quote(user)}/history/json")
    except urllib.error.HTTPError:
        return None
    for h in json.loads(body):
        if h["ContestScreenName"].split(".")[0] == cid:
            return {
                "rated": h["IsRated"], "place": h["Place"], "performance": h["Performance"],
                "old_rating": h["OldRating"], "new_rating": h["NewRating"],
            }
    return None


def clean_code(code):
    return code.replace("\r\n", "\n").replace("\r", "\n").strip("\n") + "\n"


def code_from_dir(code_dir, idx):
    """A.py / a.py / a/main.py / A/Main.java などを探す."""
    d = Path(code_dir).expanduser()
    if not d.is_dir():
        return None, None
    key = idx.lower()
    for f in sorted(d.rglob("*")):
        if not f.is_file() or len(f.relative_to(d).parts) > 2 or f.name.lower().startswith("template"):
            continue
        if f.stem.lower() == key or (f.stem.lower() == "main" and f.parent.name.lower() == key):
            return f.read_bytes(), f
    return None, None


def matches_submission(raw, length):
    """ファイルの長さが提出のコード長とほぼ同じか(改行コードの違いは許す)."""
    if not length:
        return True
    sizes = {len(raw), len(raw.replace(b"\r\n", b"\n")), len(raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))}
    return any(abs(s - length) <= max(8, length * 0.02) for s in sizes)


def find_template():
    root = code_root()
    if not root:
        return None
    for d in (root, root.parent):
        f = d / "template.py"
        if f.exists():
            return f
    return None


def prepare_dir(cid, letters="ABCDEFG"):
    """解答用フォルダ ABCxxx/ を作り,テンプレートをコピーした A.py〜G.py を置く(既存のファイルは触らない)."""
    root = code_root()
    if not root:
        print("  (解答用フォルダは未設定: tools/abc_local.json の code_root)")
        return
    d = root / contest_dir_name(cid)
    d.mkdir(parents=True, exist_ok=True)
    tpl = find_template()
    if not tpl:
        print(f"  ! テンプレートがありません: {root / 'template.py'} を置いてから "
              f"python tools/abc_tool.py prepare {cid[3:]} を実行すると {d.name}/A.py〜G.py ができます.")
        return
    made = []
    for x in letters:
        f = d / f"{x}.py"
        if not f.exists():
            f.write_bytes(tpl.read_bytes())
            made.append(f.name)
    print(f"  解答用フォルダ {d}: " + (("作成 " + ", ".join(made)) if made else "作成済み"))


# ---------------------------------------------------------------- 正誤の判定

def summarize(subs, task, start, end):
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
    if final:
        p.update(submission=final["id"], language=final["language"], length=final.get("length"))
    if p["status"] == "upsolved" and after_ac:
        p["upsolve_submission"] = after_ac[0]["id"]
    return p


def needs_explanation(p):
    return p["status"] != "ac" and len(p["index"]) == 1 and p["index"] <= EXPLAIN_UPTO


# ---------------------------------------------------------------- ページ生成

def lang_class(language):
    lang = (language or "").lower()
    for key, cls in (("python", "python"), ("pypy", "python"), ("c++", "cpp"), ("rust", "rust"),
                     ("java", "java"), ("go", "go"), ("c#", "csharp"), ("kotlin", "kotlin"),
                     ("ruby", "ruby"), ("javascript", "javascript"), ("typescript", "typescript")):
        if key in lang:
            return cls
    return "python"


def todo(text):
    return f'<p class="todo">{text}</p>'


def submission_block(p, code):
    """<!-- abc:submission:X --> ... <!-- /abc:submission:X --> の中身."""
    if code is None:
        body = todo("提出コードが未取得です.<code>python tools/abc_tool.py fetch</code> で再取得するか,ここに貼り付けてください.")
    else:
        escaped = html.escape(code.rstrip("\n"), quote=False)
        body = f'<pre><code class="language-{lang_class(p["language"])}">{escaped}</code></pre>'
    i = p["index"]
    return f"<!-- abc:submission:{i} -->\n{body}\n<!-- /abc:submission:{i} -->"


def problem_section(p, code):
    i = p["index"]
    out = [f'<h2 id="{i}">{i} - {html.escape(p["name"])}</h2>', f'<div data-abc-problem="{i}"></div>', ""]
    submitted = p["submission"] is not None
    if p["status"] == "ac":
        out += [
            "<h3>コード</h3>",
            '<div class="tabs">',
            '<div class="tab" data-label="書き直したコード">',
            todo("提出コードと同じ方針で,読みやすく書き直したコードを書く."),
            "</div>",
            '<div class="tab" data-label="コンテスト中の提出">',
            submission_block(p, code),
            "</div>",
            "</div>",
            "",
            "<h3>解き方・書き直しのポイント</h3>",
            todo("解き方を2〜3文で.書き直しで変えた点(変数名,不要な処理の削除,高速化など)を箇条書きで."),
        ]
    elif needs_explanation(p):
        out += [
            "<h3>考え方</h3>",
            todo("問題の言い換え,観察,解法の流れを順に詳しく."),
            "",
            "<h3>使うアルゴリズム</h3>",
            todo("使うアルゴリズム・データ構造と,それをどう使うか.サイト内にページがあればリンクする."),
            "",
            "<h3>計算量</h3>",
            todo("時間計算量・空間計算量と,その導き方.制約から見て間に合う理由."),
            "",
            "<h3>解法の思いつき方</h3>",
            todo("制約や問題文のどこに注目すればこの解法にたどり着けるか.似た問題で使える考え方."),
            "",
            "<h3>コード</h3>",
            '<div class="tabs">',
            '<div class="tab" data-label="解説をもとにしたコード">',
            todo("公式解説をもとにした Python のコード(サンプルで確認済みのもの)."),
            "</div>",
        ]
        if submitted:
            out += ['<div class="tab" data-label="コンテスト中の最終提出">', submission_block(p, code), "</div>"]
        out.append("</div>")
        if submitted:
            out += ["", "<h3>自分の提出の間違い</h3>",
                    todo("最終提出がなぜ通らなかったか(WA なら反例,TLE なら計算量)と,どう直せばよいか.")]
    else:
        if submitted:
            out += ["<h3>コンテスト中の最終提出</h3>", submission_block(p, code)]
        out.append("<!-- 任意: 解説を書くときは A〜E の未正答問題と同じ見出し"
                   "(考え方 / 使うアルゴリズム / 計算量 / 解法の思いつき方 / コード)で書く -->")
    return "\n".join(out)


def new_page(entry, codes):
    cid, user = entry["id"], entry.get("user") or ""
    sub_link = ""
    if user:
        sub_link = (f' / <a href="https://atcoder.jp/contests/{cid}/submissions?f.User='
                    f'{urllib.parse.quote(user)}">自分の提出</a>')
    sections = "\n\n".join(problem_section(p, codes.get(p["index"])) for p in entry["problems"])
    return f"""<!doctype html>
<!-- tools/abc_tool.py が作ったページ.「abc:submission:X」の印で囲まれた部分は再取得のときに上書きされる -->
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ABC {entry["number"]} | Algorithm Notes</title>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono&family=Noto+Sans+JP:wght@400;700&display=swap" rel="stylesheet">
<link rel="icon" type="image/svg+xml" href="../../assets/icon.svg">
<link rel="stylesheet" href="../../assets/style.css">
</head>
<body data-root="../../" data-path="abc/{cid}/">

<h1>ABC {entry["number"]}</h1>
<p class="lead">{html.escape(entry["title"])}({entry["date"]})の記録です.</p>
<p><a href="https://atcoder.jp/contests/{cid}">コンテスト</a> / <a href="https://atcoder.jp/contests/{cid}/editorial">解説一覧</a>{sub_link}</p>
<div data-abc-summary></div>

<h2>振り返り</h2>
{todo("どこまで解けたか,詰まったところ,次に活かすこと(未正答問題で学んだ考え方)を短く.")}

{sections}

<script src="../../assets/abc-data.js"></script>
<script src="../../assets/nav-data.js"></script>
<script src="../../assets/site.js"></script>
</body>
</html>
"""


def update_page(text, entry, codes):
    """既存ページの提出コード部分だけを書き換える."""
    missing = []
    for p in entry["problems"]:
        if p["submission"] is None:
            continue
        i = p["index"]
        pat = re.compile(r"<!-- abc:submission:%s -->.*?<!-- /abc:submission:%s -->" % (re.escape(i), re.escape(i)), re.S)
        if not pat.search(text):
            missing.append(i)
            continue
        if codes.get(i) is not None:
            block = submission_block(p, codes[i])
            text = pat.sub(lambda _: block, text)
    return text, missing


# ---------------------------------------------------------------- コマンド

def cmd_fetch(args):
    cid = contest_id(args.contest)
    cfg = load_config()
    user = args.user or cfg.get("user")
    if not user:
        raise ToolError("AtCoder のユーザー名が必要です: python tools/abc_tool.py fetch 487 --user あなたのID(次回からは省略可)")
    if args.user and cfg.get("user") != args.user:
        cfg["user"] = args.user
        save_config(cfg)

    print(f"[{cid}] コンテスト情報を取得中...")
    info = fetch_contest(cid)
    now = datetime.now(timezone.utc)
    if now < info["end"]:
        raise ToolError(f"{cid} はまだ終わっていません(終了 {info['end'].astimezone(JST):%Y-%m-%d %H:%M}).コンテスト終了後に実行してください.")
    start, end = int(info["start"].timestamp()), int(info["end"].timestamp())
    tasks = fetch_tasks(cid)
    editorials = fetch_editorials(cid)
    diffs = fetch_difficulties()

    print(f"[{cid}] {user} の提出を取得中(AtCoder Problems)...")
    subs = [s for s in fetch_submissions(user, start) if s["contest_id"] == cid]
    if not subs:
        print("  ! 提出が見つかりません.コンテスト直後は AtCoder Problems への反映が遅れることがあります(数分〜数十分).")
    result = fetch_result(user, cid)

    data = load_data()
    old = find_entry(data, cid) or {}
    old_problems = {p["index"]: p for p in old.get("problems", [])}
    problems = []
    for t in tasks:
        p = {"index": t["index"], "task": t["task"], "name": t["name"]}
        p.update(summarize(subs, t["task"], start, end))
        p["editorials"] = editorials.get(t["task"], [])
        apply_difficulty(p, diffs)
        if args.keep_status and t["index"] in old_problems:
            for k in ("status", "verdict", "time", "penalty", "point"):
                p[k] = old_problems[t["index"]].get(k, p[k])
        problems.append(p)

    entry = {
        "id": cid, "number": int(cid[3:]), "title": info["title"],
        "date": info["start"].astimezone(JST).strftime("%Y-%m-%d"),
        "start": info["start"].astimezone(JST).isoformat(), "duration": end - start,
        "user": user, "result": result or old.get("result"),
        "writeup": old.get("writeup", "todo"), "problems": problems,
    }

    # コードの取得
    # 優先順: --code-dir > 解答用フォルダ ABCxxx/
    # (AtCoder の提出ページはスクリプトからのアクセスがブロックされるので取りに行かない)
    codes, sources = {}, {}
    default_dir = code_root() / contest_dir_name(cid) if code_root() else None
    mismatch = []
    for p in problems:
        if p["submission"] is None:
            continue
        i = p["index"]
        if args.code_dir:
            raw, f = code_from_dir(args.code_dir, i)
            if raw is not None:
                codes[i], sources[i] = clean_code(raw.decode("utf-8")), str(f)
                continue
        if default_dir:
            raw, f = code_from_dir(default_dir, i)
            if raw is not None:
                if matches_submission(raw, p.get("length")):
                    codes[i], sources[i] = clean_code(raw.decode("utf-8")), str(f)
                else:
                    mismatch.append(f"{i}(ファイル {len(raw)}B / 提出 {p.get('length')}B)")
    if mismatch:
        print("  ! 解答用フォルダのファイルが提出と長さが違うので使いませんでした: " + ", ".join(mismatch) +
              "\n    提出後に書き換えた可能性があります.正しいコードなら --code-dir で明示してください.")

    data = [c for c in data if c["id"] != cid] + [entry]
    save_data(data)

    page = ROOT / "abc" / cid / "index.html"
    if page.exists() and not args.new_page:
        text, missing = update_page(page.read_text(encoding="utf-8"), entry, codes)
        page.write_text(text, encoding="utf-8", newline="\n")
        action = "更新"
        if missing:
            print(f"  ! ページに提出コードの欄が無い問題: {', '.join(missing)}(--new-page で作り直せます)")
    else:
        if page.exists():
            bak = page.with_suffix(".html.bak")
            bak.write_text(page.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
            print(f"  古いページを {bak.relative_to(ROOT)} に退避しました")
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(new_page(entry, codes), encoding="utf-8", newline="\n")
        action = "作成"

    # 結果表示
    label = {"ac": "AC", "upsolved": "後でAC", "wa": "不正解", "none": "未提出"}
    print(f"\n{entry['title']} ({entry['date']})  user={user}")
    for p in problems:
        t = f" {p['time'] // 60}:{p['time'] % 60:02d}" if p["time"] is not None else ""
        pen = f" (誤答{p['penalty']})" if p["penalty"] else ""
        v = f" 最終={p['verdict']}" if p["status"] != "ac" and p["verdict"] else ""
        code = ""
        if p["submission"] is not None:
            code = f"  code: {sources[p['index']]}" if p["index"] in sources else "  code: 未取得"
        mark = "  ← 解説を書く" if needs_explanation(p) else ""
        diff = f"  diff {p['difficulty']}" if p["difficulty"] is not None else "  diff -"
        print(f"  {p['index']:>2} {label[p['status']]:<5}{t}{pen}{v}{diff}{code}{mark}")
    if result:
        print(f"  順位 {result['place']}  パフォーマンス {result['performance']}  "
              f"レート {result['old_rating']} → {result['new_rating']}")
    else:
        print("  (順位・パフォーマンスはまだ出ていません.レート更新後にもう一度 fetch すると入ります)")
    if any(p["submission"] is not None and p["index"] not in codes for p in problems):
        print("\n  提出コードが無い問題があります.解答用フォルダ(ABCxxx/A.py など)に置くか,--code-dir で指定してください."
              "\n  (AtCoder の提出ページはスクリプトからは読めないので,ブラウザで開いてコピーする)")
    print(f"\n{page.relative_to(ROOT)} を{action}しました.")

    # 次のコンテストの解答用フォルダを用意しておく
    if code_root():
        print()
        prepare_dir(f"abc{entry['number'] + 1:03d}")


def cmd_prepare(args):
    cid = contest_id(args.contest)
    if not code_root():
        raise ToolError("解答用フォルダが未設定です.tools/abc_local.json に {\"code_root\": \"フォルダのパス\"} を書いてください.")
    prepare_dir(cid)


def cmd_difficulty(args):
    data = load_data()
    if not data:
        print("記録がありません")
        return
    diffs = fetch_difficulties()
    missing = []
    for c in data:
        for p in c["problems"]:
            apply_difficulty(p, diffs)
            if p["difficulty"] is None:
                missing.append(f"{c['id']}_{p['index']}")
    save_data(data)
    print(f"{len(data)} 回分の難易度を更新しました.")
    if missing:
        print("  難易度がまだ無い問題: " + ", ".join(missing) + "(コンテスト後しばらくすると出ます)")


def cmd_set(args):
    cid = contest_id(args.contest)
    data = load_data()
    entry = find_entry(data, cid)
    if not entry:
        raise ToolError(f"{cid} の記録がありません.先に python tools/abc_tool.py fetch {cid[3:]} を実行してください.")
    probs = {p["index"].upper(): p for p in entry["problems"]}
    for kv in args.changes:
        k, _, v = kv.partition("=")
        if k.upper() not in probs or v not in STATUSES:
            raise ToolError(f"{kv} が読めません(例: C=wa.状態は {' / '.join(STATUSES)})")
        probs[k.upper()]["status"] = v
    if args.writeup:
        entry["writeup"] = args.writeup
    save_data(data)
    print(f"{cid}: " + " ".join(f"{p['index']}={p['status']}" for p in entry["problems"]) + f"  writeup={entry['writeup']}")


def samples(cid, idx):
    cache = CACHE / cid / f"{idx.upper()}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    entry = find_entry(load_data(), cid)
    task = None
    if entry:
        task = next((p["task"] for p in entry["problems"] if p["index"].upper() == idx.upper()), None)
    if not task:
        task = next((t["task"] for t in fetch_tasks(cid) if t["index"].upper() == idx.upper()), None)
    if not task:
        raise ToolError(f"{cid} に問題 {idx} がありません")
    page, _ = get(f"https://atcoder.jp/contests/{cid}/tasks/{task}?lang=ja")
    page = page.split('<span class="lang-en">')[0]
    ins = dict(re.findall(r"<h3>入力例\s*(\d+)\s*</h3>\s*<pre[^>]*>(.*?)</pre>", page, re.S))
    outs = dict(re.findall(r"<h3>出力例\s*(\d+)\s*</h3>\s*<pre[^>]*>(.*?)</pre>", page, re.S))
    res = [{"name": k, "input": html.unescape(ins[k]).replace("\r\n", "\n").lstrip("\n"),
            "output": html.unescape(outs.get(k, "")).replace("\r\n", "\n").lstrip("\n")}
           for k in sorted(ins, key=int)]
    if not res:
        raise ToolError(f"{task} のサンプルが読めません")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def same_output(got, want):
    a, b = got.split(), want.split()
    if a == b:
        return True
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x == y:
            continue
        try:
            fx, fy = float(x), float(y)
        except ValueError:
            return False
        if abs(fx - fy) > 1e-6 * max(1.0, abs(fy)):
            return False
    return True


def cmd_test(args):
    cid = contest_id(args.contest)
    cmd = (args.cmd.split() if args.cmd else [sys.executable]) + [args.file]
    ok = 0
    cases = samples(cid, args.problem)
    for c in cases:
        t0 = time.time()
        try:
            r = subprocess.run(cmd, input=c["input"], capture_output=True, text=True,
                               encoding="utf-8", timeout=args.timeout)
            got, err = r.stdout, r.stderr
        except subprocess.TimeoutExpired:
            got, err = "", f"TLE(>{args.timeout}s)"
        ms = (time.time() - t0) * 1000
        good = same_output(got, c["output"]) and not err.startswith("TLE")
        ok += good
        print(f"--- 入力例 {c['name']}: {'OK' if good else 'NG'} ({ms:.0f} ms)")
        if not good:
            print("入力:\n" + c["input"].rstrip())
            print("期待:\n" + c["output"].rstrip())
            print("出力:\n" + got.rstrip())
            if err.strip():
                print("stderr:\n" + err.rstrip())
    print(f"\n{ok}/{len(cases)} OK")
    return 0 if ok == len(cases) else 1


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="AtCoder ABC の記録ツール")
    sub = ap.add_subparsers(dest="command", required=True)

    f = sub.add_parser("fetch", help="提出状況とコードを取得し,記録とページを作る/更新する")
    f.add_argument("contest", help="例: 487 / abc487")
    f.add_argument("--user", help="AtCoder のユーザー名(一度指定すると tools/abc_config.json に保存)")
    f.add_argument("--code-dir", help="提出コードを読むフォルダ(A.py, a.py, a/main.py などを探す)")
    f.add_argument("--new-page", action="store_true", help="ページを作り直す(古いページは .bak に退避)")
    f.add_argument("--keep-status", action="store_true", help="正誤は記録済みのものを使う(set で直した値を残す)")

    sub.add_parser("difficulty", help="記録済みの全コンテストの難易度を AtCoder Problems から更新する")

    s = sub.add_parser("set", help="正誤や解説の記入状況を手で直す")
    s.add_argument("contest")
    s.add_argument("changes", nargs="*", help="例: C=wa D=upsolved")
    s.add_argument("--writeup", choices=("todo", "done"))

    pr = sub.add_parser("prepare", help="解答用フォルダ ABCxxx/A.py〜G.py をテンプレートから作る")
    pr.add_argument("contest")

    t = sub.add_parser("test", help="サンプルケースでコードを試す")
    t.add_argument("contest")
    t.add_argument("problem", help="例: C")
    t.add_argument("file")
    t.add_argument("--cmd", help="実行コマンド(既定: このスクリプトを動かしている python)")
    t.add_argument("--timeout", type=float, default=10.0)

    args = ap.parse_args()
    try:
        if args.command == "fetch":
            return cmd_fetch(args) or 0
        if args.command == "prepare":
            return cmd_prepare(args) or 0
        if args.command == "difficulty":
            return cmd_difficulty(args) or 0
        if args.command == "set":
            return cmd_set(args) or 0
        return cmd_test(args)
    except ToolError as e:
        print("エラー: " + str(e), file=sys.stderr)
        return 1
    except urllib.error.URLError as e:
        print(f"エラー: 通信に失敗しました({e})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
