# Algorithm Notes

GitHub Pages で公開するアルゴリズムまとめサイト（ビルド不要の静的 HTML）。

## フォルダ構成

```
algo-notes/
├── index.html              トップ（分類一覧）
├── assets/
│   ├── nav-data.js         ★ サイドバーの構成（ページを増やしたらここに追記）
│   ├── abc-data.js         AtCoder ABC の記録（tools/abc_tool.py が書き換える）
│   ├── site.js             ヘッダー・サイドバー・パンくず・子ページ一覧・タブを生成
│   ├── abc.js              ABC の成績表・正誤バッジを描画
│   ├── diagram.js          セグ木・BIT・配列・グラフの図(SVG)をステップ表示
│   ├── icon.svg            サイトのアイコン（favicon・ヘッダーのロゴ）
│   └── style.css
├── data-structure/index.html       分類ページ
│   ├── fenwick-tree/index.html     アルゴリズムページ（画像は同じフォルダに置く）
│   ├── segment-tree/index.html
│   └── sorted-containers/index.html
├── string/index.html
│   └── suffix-array/index.html
├── search/index.html
│   └── binary-search/index.html
├── graph/index.html
│   ├── bfs/index.html
│   ├── dfs/index.html
│   ├── 01-bfs/index.html
│   ├── dijkstra/index.html
│   └── bellman-ford/index.html
├── abc/index.html                  AtCoder ABC の成績一覧
│   └── abc487/index.html           コンテストごとのページ（tools/abc_tool.py が作る）
├── library/index.html              ライブラリ（コンテストで使う自作コード.各コード1行目に参照URL）
├── tools/abc_tool.py               ABC の記録ツール（Python 標準ライブラリのみ）
├── .claude/skills/abc/SKILL.md     Claude Code で「/abc 487」と打ったときの手順
└── _template/                      新しいページのひな形（GitHub Pages には公開されない）
    ├── page/index.html             アルゴリズムページ用
    └── category/index.html         分類ページ用
```

1ページ = 1フォルダ + `index.html`。子ページはそのフォルダの中にさらにフォルダを作ります。

## ページを追加する手順

1. `_template/page/` をコピーして `分類/ページ名/` にする（例：`graph/dijkstra/`）
2. `index.html` の「★」の箇所を書き換える。`data-path` はサイトのルートからのパス
   ```html
   <body data-root="../../" data-path="graph/dijkstra/">
   ```
3. `assets/nav-data.js` の該当分類の `children` に追記
   ```js
   { title: "ダイクストラ法", path: "graph/dijkstra/", desc: "非負重みの最短経路" }
   ```

コンテストで使うコードは `library/index.html` にも載せます（`<h2 id="名前">` の節を追加し,コードの1行目に `# https://salt-lettuce.github.io/algo_notes_by_lettuce/library/#名前` を書く）.
生成AIで作ったコードは,コンテスト開始前に push して公開しておく必要があります（[AtCoder生成AI対策ルール](https://info.atcoder.jp/entry/llm-rules-ja)）.

分類を増やすときは `_template/category/` をコピーし、`nav-data.js` の一番外側に追加します。
`<div data-children></div>` を置いたところには子ページのカード一覧が自動で出ます。

## ページの書式

各アルゴリズムページは次の順で書きます（`_template/page/index.html` と同じ）。

1. `<h1>英語名（日本語名）</h1>` と `<p class="lead">〜について解説します.</p>`、あれば参考リンク
2. `<h2>〇〇について</h2>`：概要・使い道と、計算量の表（`操作` / `計算量`）
3. 操作・しくみの説明（操作ごとに `<h2>`、補足は `<h3>`、図は任意）
4. `<h2>ライブラリでの実装</h2>`：コード、実行結果、`<h3>操作一覧</h3>` の表（`操作` / `操作内容` / `計算量`）
5. 任意：使い方の例、似たものとの比較
6. `<h2>例題</h2>`：問題ごとに `<h3><a href="問題URL">問題名</a></h3>` と,解答例を `<details class="answer"><summary>解答例</summary>…</details>` に入れる（クリックで開く）。まだ例題が無くても `<h2>例題</h2>` だけは置く

- 計算量は `$O(\log N)$` のように MathJax で書く（表の中も同じ）
- 句読点は「,」「.」
- 表は `<div class="table-wrap">` で囲む
- 実行結果は `<pre class="output"><code class="nohighlight">`

## AtCoder ABC の記録

`abc/` に ABC の成績表(ABC XXX | A B C D E F G の正誤),各コンテストのページに次の内容を載せます.

- 各問題の正誤(コンテスト中に AC / 後で AC / 不正解 / 未提出),AC までの時間,誤答数,順位・パフォーマンス・レート
- 各問題の難易度(AtCoder Problems の推定値をレート色の数字で表示)
- コンテスト中の最終提出コード(AC した問題は AC したコード)と,それを読みやすく書き直したコード
- E 問題までの未正答問題:公式解説をもとにした Python のコードと,考え方・使うアルゴリズム・計算量・解法の思いつき方の解説

### コンテストが終わったら

Claude Code で次のように頼むと,取得から解説の記入まで行います(手順は `.claude/skills/abc/SKILL.md`).

```
/abc 487
```

手で行う場合は次のとおりです.

```
python tools/abc_tool.py fetch 487 --user あなたのAtCoderID   # 2回目からは --user 不要
```

1. 正誤・時間は [AtCoder Problems](https://kenkoooo.com/atcoder/) の API,順位・レートは AtCoder の成績表から取得し,`assets/abc-data.js` に記録します.
2. `abc/abc487/index.html` ができます.未記入の欄は黄色の「未記入」の枠で表示されるので,書き直したコードや解説で置き換えます.
3. 書き終えたら `python tools/abc_tool.py set 487 --writeup done`(一覧の「解説」列が ✓ になる).

- **コンテスト終了前は実行できません**(生成 AI ルール対策).
- コンテスト直後は AtCoder Problems への反映が数分〜数十分遅れることがあります.順位・レートはレート更新後にもう一度 `fetch` すると入ります.再取得してもページに書いた本文は消えません(`<!-- abc:submission:X -->` の中の提出コードだけ更新).
- 正誤を手で直す:`python tools/abc_tool.py set 487 C=wa D=upsolved`(状態は `ac` / `upsolved` / `wa` / `none`).以後の `fetch` には `--keep-status` を付ける.
- サンプルで試す:`python tools/abc_tool.py test 487 C sol.py`
- 難易度はコンテストの翌日ごろに出そろいます.`python tools/abc_tool.py difficulty` で記録済みの全コンテストの難易度を更新できます.

### 提出コードの取得

AtCoder の提出ページはログインが必要で,さらにスクリプトからのアクセスはブロックされるため,提出コードは手元のファイルから読みます.

- **解答用フォルダから読む**:下の「解答用フォルダ」を設定していれば,`ABC487/A.py` などを自動で読みます.ただし提出後に書き換えたファイルを載せないよう,AtCoder の提出のコード長とファイルの長さがほぼ同じときだけ使います.
- **フォルダを指定する**:`--code-dir フォルダ` を付けると,そのフォルダの `A.py` / `a.py` / `a/main.py` などをそのまま使います(atcoder-cli のフォルダ構成にも対応).
- どちらにも無いとき:ブラウザで自分の提出ページを開いてコードをコピーする.Claude Code ではアプリ内ブラウザで AtCoder にログインしておけば,Claude が提出ページを読んで取り込みます.

### 解答用フォルダ

`tools/abc_local.json`(この PC だけの設定で,git には入りません)に解答用フォルダの場所を書いておくと,`fetch` の最後に**次のコンテスト**のフォルダ `ABC488/A.py〜G.py` をテンプレートのコピーで作ります(すでにあるファイルは上書きしません).

```json
{
  "code_root": "D:/AtCoder/ABC"
}
```

- テンプレートは `code_root/template.py`(無ければその1つ上のフォルダの `template.py`)を使います.
- 手で作るとき:`python tools/abc_tool.py prepare 488`

## GitHub Pages で公開

1. このフォルダの中身をリポジトリのルートに置いて push
2. リポジトリの Settings → Pages → Source を「Deploy from a branch」、Branch を `main` / `(root)` に
3. 数分後に `https://<ユーザー名>.github.io/<リポジトリ名>/` で公開

## 機能

- サイドバーは ☰ で開閉（状態は記憶）、分類・子ページごとに ▸ で折りたたみ
- 現在のページはハイライトされ、その祖先は自動で展開
- ダーク/ライト切替（◐）、スマホ対応
- コードの色付け（highlight.js）、数式（MathJax、`$...$` 記法）
- タブ：`<div class="tabs"><div class="tab" data-label="名前">…</div>…</div>` と書くと切り替えタブになる
- 未記入の印：`<p class="todo">…</p>` は黄色の枠で表示される
- セグ木・BIT・配列・グラフの図（`diagram.js`）：`<figure class="diagram" data-diagram>` の中に JSON を書くと SVG で描画され、`steps` を2つ以上書くとクリックで1段階ずつ進む。書式は `assets/diagram.js` 冒頭のコメント参照
