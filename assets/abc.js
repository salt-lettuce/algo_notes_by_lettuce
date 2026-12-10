// AtCoder ABC の記録(assets/abc-data.js)を表やバッジにして表示する.
//   <div data-abc-table></div>     一覧ページ:成績のまとめと「ABC XXX | A B C D ...」の表
//   <div data-abc-summary></div>   コンテストページ:順位・パフォーマンスと各問題の正誤
//   <div data-abc-problem="C"></div> コンテストページ:問題ごとの正誤・時間・リンク
(function () {
  "use strict";

  var DATA = (window.ABC_DATA || []).slice().sort(function (a, b) { return b.number - a.number; });
  var body = document.body;
  var ROOT = body.getAttribute("data-root") || "./";
  var PATH = body.getAttribute("data-path") || "";

  var STATUS = {
    ac: { label: "AC", title: "コンテスト中に正解" },
    upsolved: { label: "後でAC", title: "コンテスト後に正解" },
    wa: { label: "不正解", title: "提出したが不正解" },
    none: { label: "未提出", title: "未提出" }
  };

  function el(tag, attrs, children) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) {
      if (attrs[k] === null || attrs[k] === undefined) continue;
      if (k === "text") e.textContent = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    (children || []).forEach(function (c) {
      if (c === null || c === undefined) return;
      e.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return e;
  }

  function fmtTime(sec) {
    if (sec === null || sec === undefined) return "";
    var m = Math.floor(sec / 60), s = sec % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  // AtCoder のレート色
  function rateClass(r) {
    if (r === null || r === undefined) return "";
    var names = ["gray", "brown", "green", "cyan", "blue", "yellow", "orange", "red"];
    return "rate-" + names[Math.min(7, Math.max(0, Math.floor(r / 400)))];
  }
  function rateSpan(r) {
    return el("span", { class: rateClass(r), text: r === null || r === undefined ? "-" : String(r) });
  }

  // 難易度(AtCoder Problems の推定値)をレート色の数字で
  function diffSpan(p, prefix) {
    if (p.difficulty === null || p.difficulty === undefined) return null;
    return el("span", {
      class: "abc-diffnum " + rateClass(p.difficulty),
      title: "難易度(AtCoder Problems の推定値" + (p.experimental ? ",試験的" : "") + ")",
      text: (prefix || "") + p.difficulty + (p.experimental ? "?" : "")
    });
  }

  function contestUrl(c) { return ROOT + "abc/" + c.id + "/"; }
  function atcoder(c, rest) { return "https://atcoder.jp/contests/" + c.id + (rest || ""); }

  function score(c) {
    return c.problems.reduce(function (s, p) { return s + (p.status === "ac" ? (p.point || 0) : 0); }, 0);
  }

  function cell(c, p, tag) {
    var info = STATUS[p.status] || STATUS.none;
    var tip = p.index + " - " + p.name +
      (p.difficulty !== null && p.difficulty !== undefined ? " [難易度 " + p.difficulty + "]" : "") + "(" + info.title +
      (p.status === "ac" ? " " + fmtTime(p.time) + (p.penalty ? ", 誤答 " + p.penalty : "") : "") +
      (p.status === "wa" && p.verdict ? ", 最終提出 " + p.verdict : "") + ")";
    var sub = p.status === "ac" ? fmtTime(p.time) + (p.penalty ? " (" + p.penalty + ")" : "") :
      p.status === "upsolved" ? "後" : p.status === "wa" ? (p.verdict || "×") : "";
    return el(tag || "a", { class: "abc-cell st-" + p.status, href: contestUrl(c) + "#" + p.index, title: tip }, [
      el("span", { class: "abc-cell-idx", text: p.index }),
      sub ? el("span", { class: "abc-cell-sub", text: sub }) : null,
      diffSpan(p)
    ]);
  }

  function legend() {
    return el("div", { class: "abc-legend" }, ["ac", "upsolved", "wa", "none"].map(function (k) {
      return el("span", null, [el("span", { class: "abc-sw st-" + k }), STATUS[k].title]);
    }));
  }

  function ratingDiff(r) {
    if (!r || !r.rated) return null;
    var d = r.new_rating - r.old_rating;
    return el("span", { class: "abc-diff " + (d >= 0 ? "up" : "down"), text: (d >= 0 ? "+" : "") + d });
  }

  // ---- 一覧ページ ----
  function renderTable(box) {
    if (!DATA.length) {
      box.appendChild(el("p", { class: "abc-empty", text: "まだ記録がありません.コンテストが終わったら python tools/abc_tool.py fetch 番号 で追加します." }));
      return;
    }
    // 列(問題番号)は全コンテストの和集合
    var cols = [];
    DATA.forEach(function (c) {
      c.problems.forEach(function (p) { if (cols.indexOf(p.index) === -1) cols.push(p.index); });
    });
    cols.sort(function (a, b) { return a.length - b.length || (a < b ? -1 : a > b ? 1 : 0); });

    // まとめ
    var rated = DATA.filter(function (c) { return c.result && c.result.rated; });
    var latest = rated.length ? rated[0].result.new_rating : null;
    var best = rated.reduce(function (m, c) { return Math.max(m, c.result.new_rating); }, 0) || null;
    var perfs = DATA.filter(function (c) { return c.result && c.result.performance; });
    var avg = perfs.length ? Math.round(perfs.reduce(function (s, c) { return s + c.result.performance; }, 0) / perfs.length) : null;
    var todo = DATA.filter(function (c) { return c.writeup !== "done"; }).length;
    var hardest = null;
    DATA.forEach(function (c) {
      c.problems.forEach(function (p) {
        if (p.status === "ac" && p.difficulty !== null && p.difficulty !== undefined &&
            (!hardest || p.difficulty > hardest.difficulty)) hardest = p;
      });
    });
    box.appendChild(el("div", { class: "abc-stats" }, [
      stat("参加", DATA.length + " 回"),
      stat("現在のレート", latest === null ? "-" : rateSpan(latest)),
      stat("最高レート", best === null ? "-" : rateSpan(best)),
      stat("平均パフォ", avg === null ? "-" : rateSpan(avg)),
      stat("AC 最高難易度", hardest ? el("span", { title: hardest.task }, [rateSpan(hardest.difficulty),
        el("span", { class: "abc-stat-note", text: " " + hardest.task.replace(/^abc0*(\d+)_(\w+)$/, function (_, n, i) { return "ABC" + n + " " + i.toUpperCase(); }) })]) : "-"),
      stat("解説 未記入", todo + " 回")
    ]));

    // 問題別の正答率
    var rateRow = el("div", { class: "abc-solve-rate" }, cols.map(function (idx) {
      var n = 0, ac = 0;
      DATA.forEach(function (c) {
        c.problems.forEach(function (p) {
          if (p.index !== idx) return;
          n++;
          if (p.status === "ac") ac++;
        });
      });
      var pct = n ? Math.round(ac / n * 100) : 0;
      return el("div", { class: "abc-rate-item", title: idx + ": " + ac + "/" + n }, [
        el("span", { class: "abc-rate-idx", text: idx }),
        el("span", { class: "abc-rate-bar" }, [el("span", { style: "width:" + pct + "%" })]),
        el("span", { class: "abc-rate-num", text: ac + "/" + n })
      ]);
    }));
    box.appendChild(el("h3", { text: "問題ごとの正答率(コンテスト中)" }));
    box.appendChild(rateRow);

    // 表
    var head = el("tr", null, [el("th", { text: "コンテスト" })]
      .concat(cols.map(function (i) { return el("th", { class: "abc-col", text: i }); }))
      .concat([el("th", { text: "得点" }), el("th", { text: "順位" }), el("th", { text: "パフォ" }), el("th", { text: "レート" }), el("th", { text: "解説" })]));
    var tbody = el("tbody");
    DATA.forEach(function (c) {
      var byIdx = {};
      c.problems.forEach(function (p) { byIdx[p.index] = p; });
      var r = c.result;
      tbody.appendChild(el("tr", null, [
        el("td", { class: "abc-name" }, [
          el("a", { href: contestUrl(c), text: "ABC " + c.number }),
          el("span", { class: "abc-date", text: c.date })
        ])
      ].concat(cols.map(function (i) {
        return el("td", { class: "abc-col" }, [byIdx[i] ? cell(c, byIdx[i]) : null]);
      })).concat([
        el("td", { class: "num", text: String(score(c)) }),
        el("td", { class: "num", text: r ? String(r.place) : "-" }),
        el("td", { class: "num" }, [r ? rateSpan(r.performance) : "-"]),
        el("td", { class: "num" }, r && r.rated ? [rateSpan(r.new_rating), " ", ratingDiff(r)] : ["-"]),
        el("td", { class: "num", text: c.writeup === "done" ? "✓" : "未", title: c.writeup === "done" ? "記入済み" : "未記入" })
      ])));
    });
    box.appendChild(el("h3", { text: "コンテスト一覧" }));
    box.appendChild(legend());
    box.appendChild(el("div", { class: "table-wrap" }, [el("table", { class: "abc-table" }, [el("thead", null, [head]), tbody])]));
  }

  function stat(label, value) {
    return el("div", { class: "abc-stat" }, [
      el("span", { class: "abc-stat-label", text: label }),
      el("span", { class: "abc-stat-value" }, [value])
    ]);
  }

  // ---- コンテストページ ----
  var cid = (PATH.match(/^abc\/([^/]+)\//) || [])[1];
  var contest = null;
  DATA.forEach(function (c) { if (c.id === cid) contest = c; });

  function renderSummary(box) {
    if (!contest) return;
    var r = contest.result;
    var items = [stat("得点", String(score(contest)))];
    if (r) {
      items.push(stat("順位", String(r.place)));
      items.push(stat("パフォーマンス", rateSpan(r.performance)));
      if (r.rated) items.push(stat("レート", el("span", null, [rateSpan(r.old_rating), " → ", rateSpan(r.new_rating), " ", ratingDiff(r)])));
      else items.push(stat("レート", "unrated"));
    }
    box.className = "abc-summary";
    box.appendChild(el("div", { class: "abc-stats" }, items));
    box.appendChild(el("div", { class: "abc-strip" }, contest.problems.map(function (p) { return cell(contest, p); })));
    box.appendChild(legend());
  }

  function renderProblem(box) {
    if (!contest) return;
    var idx = box.getAttribute("data-abc-problem");
    var p = null;
    contest.problems.forEach(function (q) { if (q.index === idx) p = q; });
    if (!p) return;
    var info = STATUS[p.status] || STATUS.none;
    var detail = [];
    if (p.status === "ac") {
      detail.push(fmtTime(p.time) + " に正解");
      if (p.penalty) detail.push("誤答 " + p.penalty);
      if (p.point) detail.push(p.point + " 点");
    } else if (p.verdict) {
      detail.push("最終提出 " + p.verdict);
    }
    var links = [el("a", { href: atcoder(contest, "/tasks/" + p.task), text: "問題文" })];
    (p.editorials || []).forEach(function (id, k) {
      links.push(el("a", { href: atcoder(contest, "/editorial/" + id), text: "公式解説" + ((p.editorials.length > 1) ? (k + 1) : "") }));
    });
    if (p.submission) links.push(el("a", { href: atcoder(contest, "/submissions/" + p.submission), text: "コンテスト中の提出" }));
    if (p.upsolve_submission) links.push(el("a", { href: atcoder(contest, "/submissions/" + p.upsolve_submission), text: "後で通した提出" }));
    box.className = "abc-problem-info";
    box.appendChild(el("span", { class: "abc-badge st-" + p.status, text: info.label }));
    var d = diffSpan(p, "難易度 ");
    if (d) box.appendChild(d);
    if (detail.length) box.appendChild(el("span", { class: "abc-detail", text: detail.join(" / ") }));
    var nav = el("span", { class: "abc-plinks" });
    links.forEach(function (a, k) { if (k) nav.appendChild(document.createTextNode(" · ")); nav.appendChild(a); });
    box.appendChild(nav);
  }

  Array.prototype.forEach.call(document.querySelectorAll("[data-abc-table]"), renderTable);
  Array.prototype.forEach.call(document.querySelectorAll("[data-abc-summary]"), renderSummary);
  Array.prototype.forEach.call(document.querySelectorAll("[data-abc-problem]"), renderProblem);

  // 表示を足したぶん位置がずれるので,#C などで開いたときは見出しまでスクロールし直す
  function scrollToHash() {
    if (location.hash.length < 2) return;
    var target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (target) target.scrollIntoView();
  }
  scrollToHash();
  if (document.readyState !== "complete") window.addEventListener("load", scrollToHash);
})();
