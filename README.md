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
│   ├── atcoder.js          AtCoder の成績表・記録ページ・解説の雛形の表示（必要なページでだけ読み込まれる）
│   ├── diagram.js          セグ木・BIT・配列・グラフの図(SVG)をステップ表示
│   ├── icon.svg            サイトのアイコン（favicon・ヘッダーのロゴ）
│   └── style.css
├── atcoder/
│   ├── index.html                  成績表（コンテスト回・各問題・パフォーマンス・レート・得点・順位）
│   ├── data.js                     成績表のデータ（tools/atcoder_table.py が生成.手で編集しない）
│   ├── tags-auto.json              自動タグのキャッシュ（tools/atcoder_table.py が生成）
│   ├── tags.json                   手で付けるタグ（自動タグを置き換える）
│   └── abc350/d/index.html         各問題の自作解説の雛形（abc/ に記録したコンテストは作らない）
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
│   ├── bellman-ford/index.html
│   └── kruskal-prim/index.html
├── abc/index.html                  atcoder/ への転送（一覧は atcoder/ にまとめた）
│   └── abc487/index.html           コンテストごとのページ（tools/abc_tool.py が作る）
├── library/index.html              ライブラリ（コンテストで使う自作コード.各コード1行目に参照URL）
├── tools/                          スクリプト（Python 標準ライブラリのみ）
│   ├── abc_tool.py                 ABC の記録ツール（fetch の最後に成績表も更新する）
│   ├── atcoder_table.py            成績表 atcoder/data.js を作る
│   ├── atcoder_common.py           上の2つが使う取得まわりの共通部品
│   └── abc_config.json             AtCoder のユーザー名（user）と改名前の名前（old_users）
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

## AtCoder の成績表

`atcoder/` に,参加した全コンテストの「コンテスト回 | A〜G 問題と難易度 | パフォーマンス | レート | 得点 | 順位」の表を出します.
コンテストが終わったら下の「AtCoder ABC の記録」の手順(`/abc 487`)で記録すると,最後に成績表も更新されます.成績表だけ更新するときは次を実行します.

```
python tools/atcoder_table.py
```

- 成績は AtCoder の参加履歴,問題名・難易度・提出は AtCoder Problems から取ります.ユーザー名は `tools/abc_config.json` の `user` です
- AtCoder Problems は改名前の提出を古い名前のまま持っているので,改名前の名前を `old_users` に書いて合算します
- 得点は「コンテスト時間中に AC した問題の配点の合計」です.AtCoder Problems に提出が無いコンテストは「?」になります
- 問題の色は 緑: コンテスト中にAC,青: コンテスト後にAC,黄: 提出したがACなし(記録ページの色と同じ).記録したコンテストは記録の正誤(`set` で直した値)を使います
- タグは各問題の公式解説の本文をキーワードで判定して自動で付けます(`tools/atcoder_table.py` の `TAG_RULES`).一度付けたタグは `atcoder/tags-auto.json` に残るので,新しい問題の解説だけ取りに行きます.全部付け直すときは `--retag`,解説を取りに行かないときは `--no-tags`
- 自動タグが合わないときは `atcoder/tags.json` に `{"abc487_d": ["ソート", "構築"]}` のように書くと,その問題のタグを置き換えます
- 問題名のリンク先は,記録したコンテストなら記録ページ(`abc/abc487/#D`),それ以外は自作解説の雛形 `atcoder/<コンテスト>/<問題>/` です.雛形に書いたら先頭の `<!-- 未記入: ... -->` の行を消すと,成績表で「✎」付きになります(雛形のままのページは更新のたびにテンプレートから作り直されます)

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

成績の一覧は `atcoder/`(上の「AtCoder の成績表を更新する」)にまとめています.`tools/abc_tool.py` で記録したコンテストは `abc/abc487/` のようなページができ,成績表のコンテスト回の「✎ 記録」や問題名からそのページに飛びます.コンテストのページには次の内容を載せます.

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
3. 最後に成績表 `atcoder/data.js` も更新します(`--no-table` で省略).
4. 書き終えたら `python tools/abc_tool.py set 487 --writeup done`(成績表の問題名に ✎ が付く).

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

### 順位表を保存する(任意)

コンテストが終わったら,AtCoder にログインしたブラウザで `https://atcoder.jp/contests/abc488/standings/json` を開き,解答用フォルダの `ABC488/standings.json`(`488.json` でも可)に保存しておくと,`fetch` と成績表の更新がそのファイルも使います.

- **難易度**:AtCoder Problems と同じ方法で計算するので,翌日を待たずに入ります.参加者ごとのコンテスト前のレート(参加回数による補正と 400 未満の圧縮を外した内部レート)と正誤から,「内部レート $r$ の人が解く確率 $1 / (1 + 6^{(d - r)/400})$ の和が AC 人数に一致する $d$」を二分探索で求めます.ABC487 で全問 AtCoder Problems の値と一致することを確かめました.
- **自分のコンテスト中の結果**:正誤・AC までの時間・誤答数を順位表の自分の行から読むので,AtCoder Problems への反映を待たなくてよくなります(「後でAC」と提出コードは反映後にもう一度 `fetch` すると入ります).
- **問題名・配点**:AtCoder Problems にまだコンテストが無くても,成績表に問題が並びます.
- ファイルは数 MB あります.解答用フォルダに置くだけで,このリポジトリには入れません.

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
