// サイドバーの構成。ページを増やしたらここに追記する。
// path はサイトのルートからの相対パス（末尾は "/"）。
window.NAV_DATA = [
  {
    title: "AtCoder",
    path: "atcoder/",
    desc: "コンテストの成績と各問題の自作解説"
  },
  {
    title: "データ構造",
    path: "data-structure/",
    desc: "区間クエリや順序付き集合など",
    children: [
      { title: "Fenwick Tree (BIT)", path: "data-structure/fenwick-tree/", desc: "一点更新・区間和を O(log N)" },
      { title: "Segment Tree", path: "data-structure/segment-tree/", desc: "モノイドの区間クエリ・一点更新を O(log N)" },
      { title: "SortedContainers", path: "data-structure/sorted-containers/", desc: "SortedList / SortedSet / SortedDict" }
    ]
  },
  {
    title: "文字列",
    path: "string/",
    desc: "文字列アルゴリズム",
    children: [
      { title: "Suffix Array", path: "string/suffix-array/", desc: "接尾辞を辞書順に並べた配列" }
    ]
  },
  {
    title: "探索",
    path: "search/",
    desc: "値や境界を効率よく探す",
    children: [
      { title: "Binary Search", path: "search/binary-search/", desc: "ソート済み配列の探索を O(log N)" }
    ]
  },
  {
    title: "グラフ",
    path: "graph/",
    desc: "頂点と辺からなるグラフのアルゴリズム",
    children: [
      { title: "Kruskal / Prim", path: "graph/kruskal-prim/", desc: "最小全域木を O(M log M) で求める" }
    ]
  },
  {
    title: "ライブラリ",
    path: "library/",
    desc: "コンテストで使う自作コード(参照URL付き)"
  }
];
