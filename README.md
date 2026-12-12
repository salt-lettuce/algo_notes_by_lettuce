# Algorithm Notes

GitHub Pages で公開するアルゴリズムまとめサイト（ビルド不要の静的 HTML）。

## フォルダ構成

```
algo-notes/
├── index.html              トップ（分類一覧）
├── assets/
│   ├── nav-data.js         ★ サイドバーの構成（ページを増やしたらここに追記）
│   ├── site.js             ヘッダー・サイドバー・パンくず・子ページ一覧を生成
│   ├── diagram.js          セグ木・BIT・配列・グラフの図(SVG)をステップ表示
│   ├── icon.svg            サイトのアイコン（favicon・ヘッダーのロゴ）
│   └── style.css
├── atcoder/
│   ├── index.html                  成績表（コンテスト回・各問題・パフォーマンス・レート・得点・順位）
│   ├── atcoder.js                  data.js から成績表・タグの絞り込み・各問題の情報欄を作る
│   ├── update.py                   ★ data.js を作り直すスクリプト（コンテストに出たら実行）
│   ├── data.js                     update.py が生成（手で編集しない）
│   ├── tags-auto.json              自動タグのキャッシュ（update.py が生成）
│   ├── tags.json                   手で付けるタグ（自動タグを上書き）
│   └── abc487/d/index.html         各問題の自作解説（update.py が雛形を作る）
├── data-structure/index.html       分類ページ
│   ├── fenwick-tree/index.html     アルゴリズムページ（画像は同じフォルダに置く）
│   ├── segment-tree/index.html
│   └── sorted-containers/index.html
├── string/index.html
│   └── suffix-array/index.html
├── search/index.html
│   └── binary-search/index.html
├── graph/index.html
│   └── kruskal-prim/index.html
├── library/index.html              ライブラリ（コンテストで使う自作コード.各コード1行目に参照URL）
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

## AtCoder の成績表を更新する

コンテストに出たら,リポジトリのルートで次を実行して push します.

```
py atcoder/update.py
```

- 成績（パフォーマンス・レート・順位）は AtCoder の `users/salt_lettuce/history/json`,問題名・難易度・提出は AtCoder Problems から取ります
- 得点は「コンテスト時間中に AC した問題の配点の合計」です.AtCoder Problems に提出が無いコンテストは「?」になります.アカウント名を変えた場合,改名前の提出は古い名前のまま残っているので,`update.py` の `OLD_USERS` に古い名前を書くと合算します
- 問題の色は 緑: コンテスト中にAC,青: コンテスト後にAC,黄: 提出したがACなし
- タグは各問題の公式解説の本文をキーワードで判定して自動で付けます（`update.py` の `TAG_RULES`）.一度付けたタグは `tags-auto.json` に残るので,新しい問題の解説だけ取りに行きます.全部付け直すときは `--retag`,解説を取りに行かないときは `--no-tags`
- 自動タグが合わないときは `atcoder/tags.json` に `{"abc487_d": ["ソート", "構築"]}` のように書くと,その問題のタグを置き換えます
- 各問題の自作解説 `atcoder/<コンテスト>/<問題>/index.html` は,無ければ雛形が作られます.書いたら先頭の `<!-- 未記入: ... -->` の行を消すと,成績表で「✎」付きになります

## ページの書式

各アルゴリズムページは次の順で書きます（`_template/page/index.html` と同じ）。

1. `<h1>英語名（日本語名）</h1>` と `<p class="lead">〜について解説します.</p>`、あれば参考リンク
2. `<h2>〇〇について</h2>`：概要・使い道と、計算量の表（`操作` / `計算量`）
3. 操作・しくみの説明（操作ごとに `<h2>`、補足は `<h3>`、図は任意）
4. `<h2>ライブラリでの実装</h2>`：コード、実行結果、`<h3>操作一覧</h3>` の表（`操作` / `操作内容` / `計算量`）
5. 任意：使い方の例、似たものとの比較

- 計算量は `$O(\log N)$` のように MathJax で書く（表の中も同じ）
- 句読点は「,」「.」
- 表は `<div class="table-wrap">` で囲む
- 実行結果は `<pre class="output"><code class="nohighlight">`

## GitHub Pages で公開

1. このフォルダの中身をリポジトリのルートに置いて push
2. リポジトリの Settings → Pages → Source を「Deploy from a branch」、Branch を `main` / `(root)` に
3. 数分後に `https://<ユーザー名>.github.io/<リポジトリ名>/` で公開

## 機能

- サイドバーは ☰ で開閉（状態は記憶）、分類・子ページごとに ▸ で折りたたみ
- 現在のページはハイライトされ、その祖先は自動で展開
- ダーク/ライト切替（◐）、スマホ対応
- コードの色付け（highlight.js）、数式（MathJax、`$...$` 記法）
- セグ木・BIT・配列・グラフの図（`diagram.js`）：`<figure class="diagram" data-diagram>` の中に JSON を書くと SVG で描画され、`steps` を2つ以上書くとクリックで1段階ずつ進む。書式は `assets/diagram.js` 冒頭のコメント参照
