// AtCoder の成績表(atcoder/)と,各問題の解説ページの情報欄を data.js から作る
(function () {
  "use strict";

  var DATA = window.ATCODER_DATA || { contests: [] };
  // tools/abc_tool.py で記録したコンテスト(abc/abcNNN/ に提出コードと解説がある)
  var RECORDS = {};
  (window.ABC_DATA || []).forEach(function (r) { RECORDS[r.id] = r; });

  // 問題のリンク先: 記録したコンテストは abc/abcNNN/#X,それ以外は atcoder/abcNNN/x/
  function problemLink(c, p) {
    var r = RECORDS[c.id];
    if (!r) return { href: c.id + "/" + p.index.toLowerCase() + "/", written: p.written };
    var rp = r.problems.filter(function (q) { return q.index === p.index; })[0] || {};
    // 記録では E 問題までと,AC した問題に解説を書く
    var covered = (p.index.length === 1 && p.index <= "E") || rp.status === "ac" || rp.status === "upsolved";
    return { href: "../abc/" + c.id + "/#" + p.index, written: r.writeup === "done" && covered };
  }
  var COLORS = ["gray", "brown", "green", "cyan", "blue", "yellow", "orange", "red"];

  function el(tag, attrs, children) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) {
      if (k === "text") e.textContent = attrs[k];
      else if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    }
    (children || []).forEach(function (c) {
      if (c != null) e.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return e;
  }

  function rateClass(r) {
    return r == null ? "" : "rc-" + COLORS[Math.max(0, Math.min(7, Math.floor(r / 400)))];
  }

  // 難易度: 色の円(色の中での位置だけ塗る)+ 数値
  function diffView(p) {
    if (p.diff == null) return el("span", { class: "ac-diff ac-muted", text: "難易度 -" });
    var fill = p.diff >= 3200 ? 100 : (p.diff % 400) / 4;
    return el("span", { class: "ac-diff " + rateClass(p.diff), title: p.exp ? "参考値(試験的)" : null }, [
      el("span", { class: "ac-circle", style: "--fill:" + fill + "%" }),
      String(p.diff) + (p.exp ? "*" : "")
    ]);
  }

  function taskUrl(c, p) { return "https://atcoder.jp/contests/" + c.id + "/tasks/" + p.id; }

  var STATUS = { ac: "コンテスト中にAC", late: "コンテスト後にAC", wa: "不正解(ACなし)", unknown: "提出データなし" };

  // ---- 成績表 ----
  var box = document.querySelector("[data-atcoder-table]");
  if (box) {
    var contests = DATA.contests;
    var cols = contests.reduce(function (m, c) { return Math.max(m, c.problems.length); }, 0);
    var selected = new URLSearchParams(location.search).getAll("tag");

    // 概要
    var summary = document.querySelector("[data-atcoder-summary]");
    if (summary && contests.length) {
      var best = contests.reduce(function (m, c) { return Math.max(m, c.newRating); }, 0);
      var now = contests[0].newRating;
      summary.className = "ac-summary";
      summary.appendChild(el("span", null, ["現在のレート ", el("strong", { class: rateClass(now), text: String(now) })]));
      summary.appendChild(el("span", null, ["最高 ", el("strong", { class: rateClass(best), text: String(best) })]));
      summary.appendChild(el("span", { text: "参加 " + contests.length + " 回" }));
      summary.appendChild(el("span", { class: "ac-muted", text: "更新 " + DATA.updated }));
    }

    // タグの一覧(多い順)
    var counts = {};
    contests.forEach(function (c) {
      c.problems.forEach(function (p) { p.tags.forEach(function (t) { counts[t] = (counts[t] || 0) + 1; }); });
    });
    var allTags = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a] || (a < b ? -1 : 1); });

    var chipBox = el("div", { class: "ac-chips" });
    var info = el("span", { class: "ac-muted" });
    var clear = el("button", { type: "button", class: "ac-clear", text: "絞り込み解除" });
    var legend = el("div", { class: "ac-legend" }, [
      el("span", null, [el("i", { class: "sw ac-st-ac" }), STATUS.ac]),
      el("span", null, [el("i", { class: "sw ac-st-late" }), STATUS.late]),
      el("span", null, [el("i", { class: "sw ac-st-wa" }), STATUS.wa]),
      el("span", { text: "✎ 解説を書いた問題" }),
      el("span", { text: "得点 ? : " + STATUS.unknown })
    ]);
    box.appendChild(el("div", { class: "ac-filter" }, [
      el("div", { class: "ac-filter-head" }, [el("strong", { text: "タグで絞り込み" }), info, clear]),
      chipBox
    ]));
    box.appendChild(legend);

    function tagButton(t, extraClass) {
      var b = el("button", { type: "button", class: "ac-tag" + (extraClass || ""), "data-tag": t, text: t });
      b.addEventListener("click", function () { toggle(t); });
      return b;
    }
    allTags.forEach(function (t) {
      var b = tagButton(t, " ac-chip");
      b.appendChild(el("small", { text: String(counts[t]) }));
      chipBox.appendChild(b);
    });
    if (!allTags.length) chipBox.appendChild(el("span", { class: "ac-muted", text: "タグはまだありません." }));

    // 表
    var headRow = el("tr", null, [el("th", { text: "コンテスト回" })]);
    for (var i = 0; i < cols; i++) {
      var label = String.fromCharCode(65 + i);
      headRow.appendChild(el("th", { class: "ac-pcol" }, [label + "問題", el("br"), el("small", { text: "難易度" })]));
    }
    ["パフォーマンス", "レート", "得点", "順位"].forEach(function (h) { headRow.appendChild(el("th", { text: h })); });
    var tbody = el("tbody");
    var rows = [];

    contests.forEach(function (c) {
      var tr = el("tr");
      tr.appendChild(el("td", { class: "ac-contest" }, [
        el("a", { href: "https://atcoder.jp/contests/" + c.id, title: c.name, text: c.id.toUpperCase() }),
        el("br"),
        el("small", { class: "ac-muted", text: c.start }),
        RECORDS[c.id] ? el("br") : null,
        RECORDS[c.id] ? el("a", { class: "ac-record", href: "../abc/" + c.id + "/", text: "✎ 記録" }) : null
      ]));
      var cells = [];
      for (var i = 0; i < cols; i++) {
        var p = c.problems[i];
        if (!p) { tr.appendChild(el("td", { class: "ac-prob ac-empty" })); continue; }
        var link = problemLink(c, p);
        var td = el("td", { class: "ac-prob" + (p.status ? " ac-st-" + p.status : ""), title: STATUS[p.status] || null }, [
          el("a", {
            class: "ac-pname" + (link.written ? " written" : ""),
            href: link.href,
            title: p.index + " - " + p.name
          }, [(link.written ? "✎ " : "") + p.name]),
          diffView(p),
          el("div", { class: "ac-ptags" }, p.tags.map(function (t) { return tagButton(t); }))
        ]);
        tr.appendChild(td);
        cells.push({ td: td, tags: p.tags });
      }
      var diff = c.newRating - c.oldRating;
      tr.appendChild(el("td", { class: "ac-num" }, c.perf == null
        ? [el("span", { class: "ac-muted", text: "Unrated" })]
        : [el("strong", { class: rateClass(c.perf), text: String(c.perf) })]));
      tr.appendChild(el("td", { class: "ac-num" }, [
        el("strong", { class: rateClass(c.newRating), text: String(c.newRating) }),
        el("br"),
        el("small", { class: "ac-muted", text: c.rated ? "(" + (diff >= 0 ? "+" : "") + diff + ")" : "" })
      ]));
      tr.appendChild(el("td", { class: "ac-num", title: c.score == null ? STATUS.unknown : null, text: c.score == null ? "?" : String(c.score) }));
      tr.appendChild(el("td", { class: "ac-num", text: c.place + "位" }));
      tbody.appendChild(tr);
      rows.push({ tr: tr, cells: cells });
    });
    box.appendChild(el("div", { class: "table-wrap" }, [
      el("table", { class: "ac-table" }, [el("thead", null, [headRow]), tbody])
    ]));

    // 絞り込み: 選んだタグを全部持つ問題だけ残す
    function apply() {
      var shownRows = 0, shownProbs = 0;
      rows.forEach(function (r) {
        var any = false;
        r.cells.forEach(function (cell) {
          var ok = selected.every(function (t) { return cell.tags.indexOf(t) !== -1; });
          cell.td.classList.toggle("ac-dim", selected.length > 0 && !ok);
          if (ok) { any = true; shownProbs++; }
        });
        r.tr.hidden = selected.length > 0 && !any;
        if (!r.tr.hidden) shownRows++;
      });
      Array.prototype.forEach.call(box.querySelectorAll(".ac-tag"), function (b) {
        b.classList.toggle("on", selected.indexOf(b.getAttribute("data-tag")) !== -1);
      });
      clear.hidden = !selected.length;
      info.textContent = selected.length ? shownRows + " コンテスト / " + shownProbs + " 問" : "";
      var q = new URLSearchParams();
      selected.forEach(function (t) { q.append("tag", t); });
      history.replaceState(null, "", location.pathname + (selected.length ? "?" + q : ""));
    }
    function toggle(t) {
      var k = selected.indexOf(t);
      if (k === -1) selected.push(t); else selected.splice(k, 1);
      apply();
    }
    clear.addEventListener("click", function () { selected = []; apply(); });
    apply();
  }

  // ---- 各問題の解説ページの情報欄 ----
  var pid = document.body.getAttribute("data-problem");
  var infoBox = document.querySelector("[data-problem-info]");
  if (pid && infoBox) {
    var found = null;
    DATA.contests.forEach(function (c) {
      c.problems.forEach(function (p) { if (p.id === pid) found = { c: c, p: p }; });
    });
    if (!found) return;
    var c = found.c, p = found.p;
    var list = "../../";
    infoBox.className = "table-wrap";
    infoBox.appendChild(el("table", { class: "ac-info" }, [el("tbody", null, [
      el("tr", null, [el("th", { text: "コンテスト" }), el("td", null, [
        el("a", { href: "https://atcoder.jp/contests/" + c.id, text: c.name }), " (" + c.start + ")"])]),
      el("tr", null, [el("th", { text: "難易度" }), el("td", null, [diffView(p),
        p.point != null ? " / 配点 " + p.point + " 点" : null])]),
      el("tr", null, [el("th", { text: "結果" }), el("td", { text: STATUS[p.status] || "未提出" })]),
      el("tr", null, [el("th", { text: "タグ" }), el("td", { class: "ac-ptags" }, p.tags.length
        ? p.tags.map(function (t) {
            return el("a", { class: "ac-tag", href: list + "?tag=" + encodeURIComponent(t), text: t });
          })
        : ["なし"])]),
      el("tr", null, [el("th", { text: "リンク" }), el("td", null, [
        el("a", { href: taskUrl(c, p), text: "問題文" }), " / ",
        el("a", { href: taskUrl(c, p) + "/editorial", text: "公式解説" }), " / ",
        el("a", { href: list, text: "成績表に戻る" })])])
    ])]));
  }
})();
