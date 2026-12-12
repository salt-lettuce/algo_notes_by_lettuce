// AtCoder まわりの表示.site.js が下の目印のあるページでだけ読み込む.
//   成績表(atcoder/)               <div data-atcoder-summary> <div data-atcoder-table>  … atcoder/data.js
//   解説の雛形(atcoder/abcNNN/x/)  <div data-problem-info>(body の data-problem)      … atcoder/data.js
//   記録ページ(abc/abcNNN/)        <div data-abc-summary> <div data-abc-problem="C">   … assets/abc-data.js
// atcoder/data.js は tools/atcoder_table.py,assets/abc-data.js は tools/abc_tool.py が作る.
(function () {
  "use strict";

  var body = document.body;
  var ROOT = body.getAttribute("data-root") || "./";
  var PATH = body.getAttribute("data-path") || "";
  var TABLE = window.ATCODER_DATA || { contests: [] };
  var RECORDS = {};
  (window.ABC_DATA || []).forEach(function (r) { RECORDS[r.id] = r; });

  // 問題の結果(atcoder/data.js と abc-data.js で共通)
  var STATUS = {
    ac: { label: "AC", title: "コンテスト中にAC" },
    upsolved: { label: "後でAC", title: "コンテスト後にAC" },
    wa: { label: "不正解", title: "不正解(ACなし)" },
    none: { label: "未提出", title: "未提出" },
    unknown: { label: "?", title: "提出データなし" }
  };

  // ---------------------------------------------------------------- 共通

  function el(tag, attrs, children) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) {
      if (attrs[k] == null) continue;
      if (k === "text") e.textContent = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    (children || []).forEach(function (c) {
      if (c != null) e.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return e;
  }

  function rateClass(r) {
    if (r == null) return "";
    var names = ["gray", "brown", "green", "cyan", "blue", "yellow", "orange", "red"];
    return "rate-" + names[Math.max(0, Math.min(7, Math.floor(r / 400)))];
  }
  function rateSpan(r) {
    return el("span", { class: rateClass(r), text: r == null ? "-" : String(r) });
  }

  function fmtTime(sec) {
    if (sec == null) return "";
    var m = Math.floor(sec / 60), s = sec % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  // 難易度(AtCoder Problems の推定値): 色の円(色の中での位置だけ塗る)+ 数値
  function diffView(d, experimental, prefix) {
    if (d == null) return el("span", { class: "diff ac-muted", text: (prefix || "") + "-" });
    var fill = d >= 3200 ? 100 : (d % 400) / 4;
    return el("span", {
      class: "diff " + rateClass(d),
      title: "難易度(AtCoder Problems の推定値" + (experimental ? ",試験的" : "") + ")"
    }, [(prefix || ""), el("span", { class: "diff-circle", style: "--fill:" + fill + "%" }),
      d + (experimental ? "?" : "")]);
  }

  function legend(keys, extra) {
    return el("div", { class: "st-legend" }, keys.map(function (k) {
      return el("span", null, [el("i", { class: "st-sw st-" + k }), STATUS[k].title]);
    }).concat((extra || []).map(function (t) { return el("span", { text: t }); })));
  }

  function atcoder(cid, rest) { return "https://atcoder.jp/contests/" + cid + (rest || ""); }
  function recordUrl(cid) { return ROOT + "abc/" + cid + "/"; }
  function recordProblem(cid, index) {
    var r = RECORDS[cid];
    return r ? r.problems.filter(function (q) { return q.index === index; })[0] || null : null;
  }
  // 記録では E 問題までと,AC した問題に解説を書く(.claude/skills/abc/SKILL.md)
  function recordWritten(cid, rp) {
    return RECORDS[cid].writeup === "done" &&
      ((rp.index.length === 1 && rp.index <= "E") || rp.status === "ac" || rp.status === "upsolved");
  }
  function recordScore(r) {
    return r.problems.reduce(function (s, p) { return s + (p.status === "ac" ? (p.point || 0) : 0); }, 0);
  }

  // ---------------------------------------------------------------- 成績表(atcoder/)

  function renderSummary(box) {
    var cs = TABLE.contests;
    if (!cs.length) return;
    var best = cs.reduce(function (m, c) { return Math.max(m, c.newRating); }, 0);
    box.className = "ac-summary";
    box.appendChild(el("span", null, ["現在のレート ", rateSpan(cs[0].newRating)]));
    box.appendChild(el("span", null, ["最高 ", rateSpan(best)]));
    box.appendChild(el("span", { text: "参加 " + cs.length + " 回" }));
    box.appendChild(el("span", { class: "ac-muted", text: "更新 " + TABLE.updated }));
  }

  function renderTable(box) {
    var contests = TABLE.contests;
    var cols = contests.reduce(function (m, c) { return Math.max(m, c.problems.length); }, 0);
    var selected = new URLSearchParams(location.search).getAll("tag");

    // タグの一覧(多い順)
    var counts = {};
    contests.forEach(function (c) {
      c.problems.forEach(function (p) { p.tags.forEach(function (t) { counts[t] = (counts[t] || 0) + 1; }); });
    });
    var allTags = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a] || (a < b ? -1 : 1); });

    function tagButton(t, cls) {
      var b = el("button", { type: "button", class: "ac-tag" + (cls || ""), "data-tag": t, text: t });
      b.addEventListener("click", function () { toggle(t); });
      return b;
    }
    var chipBox = el("div", { class: "ac-chips" }, allTags.map(function (t) {
      var b = tagButton(t, " ac-chip");
      b.appendChild(el("small", { text: String(counts[t]) }));
      return b;
    }));
    if (!allTags.length) chipBox.appendChild(el("span", { class: "ac-muted", text: "タグはまだありません." }));
    var info = el("span", { class: "ac-muted" });
    var clear = el("button", { type: "button", class: "ac-clear", text: "絞り込み解除" });
    box.appendChild(el("div", { class: "ac-filter" }, [
      el("div", { class: "ac-filter-head" }, [el("strong", { text: "タグで絞り込み" }), info, clear]),
      chipBox
    ]));
    box.appendChild(legend(["ac", "upsolved", "wa"], ["✎ 解説を書いた問題", "得点 ? : " + STATUS.unknown.title]));

    // 表
    var headRow = el("tr", null, [el("th", { text: "コンテスト回" })]);
    for (var i = 0; i < cols; i++) {
      headRow.appendChild(el("th", null, [String.fromCharCode(65 + i) + "問題", el("br"), el("small", { text: "難易度" })]));
    }
    ["パフォーマンス", "レート", "得点", "順位"].forEach(function (h) { headRow.appendChild(el("th", { text: h })); });
    var tbody = el("tbody");
    var rows = [];

    contests.forEach(function (c) {
      var record = RECORDS[c.id];
      var tr = el("tr");
      tr.appendChild(el("td", { class: "ac-contest" }, [
        el("a", { href: atcoder(c.id), title: c.name, text: c.id.toUpperCase() }),
        el("br"),
        el("small", { class: "ac-muted", text: c.start }),
        record ? el("br") : null,
        record ? el("a", { class: "ac-record", href: recordUrl(c.id), text: "✎ 記録" }) : null
      ]));
      var cells = [];
      for (var i = 0; i < cols; i++) {
        var p = c.problems[i];
        if (!p) { tr.appendChild(el("td", { class: "ac-prob" })); continue; }
        // 記録したコンテストは記録の正誤(set で手直しした値)と解説ページを使う
        var rp = record && recordProblem(c.id, p.index);
        var status = rp ? rp.status : p.status;
        var written = rp ? recordWritten(c.id, rp) : p.written;
        var href = rp ? recordUrl(c.id) + "#" + p.index : ROOT + "atcoder/" + c.id + "/" + p.index.toLowerCase() + "/";
        var colored = status === "ac" || status === "upsolved" || status === "wa";
        var td = el("td", { class: "ac-prob" + (colored ? " st-" + status : ""), title: STATUS[status].title }, [
          el("a", { class: "ac-pname" + (written ? " written" : ""), href: href, title: p.index + " - " + p.name },
            [(written ? "✎ " : "") + p.name]),
          diffView(p.diff, p.exp),
          el("div", { class: "ac-ptags" }, p.tags.map(function (t) { return tagButton(t); }))
        ]);
        tr.appendChild(td);
        cells.push({ td: td, tags: p.tags });
      }
      var score = record ? recordScore(record) : c.score;
      var diff = c.newRating - c.oldRating;
      tr.appendChild(el("td", { class: "ac-num" },
        [c.perf == null ? el("span", { class: "ac-muted", text: "Unrated" }) : rateSpan(c.perf)]));
      tr.appendChild(el("td", { class: "ac-num" }, [rateSpan(c.newRating), el("br"),
        el("small", { class: "ac-muted", text: c.rated ? "(" + (diff >= 0 ? "+" : "") + diff + ")" : "" })]));
      tr.appendChild(el("td", { class: "ac-num", title: score == null ? STATUS.unknown.title : null,
        text: score == null ? "?" : String(score) }));
      tr.appendChild(el("td", { class: "ac-num", text: c.place + "位" }));
      tbody.appendChild(tr);
      rows.push({ tr: tr, cells: cells });
    });
    box.appendChild(el("div", { class: "table-wrap" }, [
      el("table", { class: "ac-table" }, [el("thead", null, [headRow]), tbody])
    ]));

    // 絞り込み: 選んだタグを全部持つ問題だけ残す.選んだタグは URL(?tag=DP)にも残す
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

  // ---------------------------------------------------------------- 解説の雛形(atcoder/abcNNN/x/)

  function renderStubInfo(box) {
    var task = body.getAttribute("data-problem"), c = null, p = null;
    TABLE.contests.forEach(function (cc) {
      cc.problems.forEach(function (pp) { if (pp.id === task) { c = cc; p = pp; } });
    });
    if (!p) return;
    var list = ROOT + "atcoder/";
    var taskUrl = atcoder(c.id, "/tasks/" + p.id);
    function row(th, td) { return el("tr", null, [el("th", { text: th }), td]); }
    box.className = "table-wrap";
    box.appendChild(el("table", { class: "ac-info" }, [el("tbody", null, [
      row("コンテスト", el("td", null, [el("a", { href: atcoder(c.id), text: c.name }), " (" + c.start + ")"])),
      row("難易度", el("td", null, [diffView(p.diff, p.exp), p.point != null ? " / 配点 " + p.point + " 点" : null])),
      row("結果", el("td", { text: STATUS[p.status].title })),
      row("タグ", el("td", { class: "ac-ptags" }, p.tags.length
        ? p.tags.map(function (t) { return el("a", { class: "ac-tag", href: list + "?tag=" + encodeURIComponent(t), text: t }); })
        : ["なし"])),
      row("リンク", el("td", null, [el("a", { href: taskUrl, text: "問題文" }), " / ",
        el("a", { href: taskUrl + "/editorial", text: "公式解説" }), " / ",
        el("a", { href: list, text: "成績表に戻る" })]))
    ])]));
  }

  // ---------------------------------------------------------------- 記録ページ(abc/abcNNN/)

  var recordId = (PATH.match(/^abc\/([^/]+)\//) || [])[1];
  var record = RECORDS[recordId] || null;

  function stat(label, value) {
    return el("div", { class: "abc-stat" }, [
      el("span", { class: "abc-stat-label", text: label }),
      el("span", { class: "abc-stat-value" }, [value])
    ]);
  }

  function ratingDiff(r) {
    if (!r || !r.rated) return null;
    var d = r.new_rating - r.old_rating;
    return el("span", { class: "abc-diff " + (d >= 0 ? "up" : "down"), text: (d >= 0 ? "+" : "") + d });
  }

  function problemCell(p) {
    var info = STATUS[p.status] || STATUS.none;
    var tip = p.index + " - " + p.name + "(" + info.title +
      (p.status === "ac" ? " " + fmtTime(p.time) + (p.penalty ? ", 誤答 " + p.penalty : "") : "") +
      (p.status === "wa" && p.verdict ? ", 最終提出 " + p.verdict : "") + ")";
    var sub = p.status === "ac" ? fmtTime(p.time) + (p.penalty ? " (" + p.penalty + ")" : "") :
      p.status === "upsolved" ? "後" : p.status === "wa" ? (p.verdict || "×") : "";
    return el("a", { class: "abc-cell st-" + p.status, href: "#" + p.index, title: tip }, [
      el("span", { class: "abc-cell-idx", text: p.index }),
      sub ? el("span", { class: "abc-cell-sub", text: sub }) : null,
      p.difficulty != null ? diffView(p.difficulty, p.experimental) : null
    ]);
  }

  function renderRecordSummary(box) {
    if (!record) return;
    var r = record.result;
    var items = [stat("得点", String(recordScore(record)))];
    if (r) {
      items.push(stat("順位", String(r.place)));
      items.push(stat("パフォーマンス", rateSpan(r.performance)));
      items.push(stat("レート", r.rated
        ? el("span", null, [rateSpan(r.old_rating), " → ", rateSpan(r.new_rating), " ", ratingDiff(r)])
        : "unrated"));
    }
    box.className = "abc-summary";
    box.appendChild(el("div", { class: "abc-stats" }, items));
    box.appendChild(el("div", { class: "abc-strip" }, record.problems.map(problemCell)));
    box.appendChild(legend(["ac", "upsolved", "wa", "none"]));
  }

  function renderRecordProblem(box) {
    if (!record) return;
    var p = recordProblem(record.id, box.getAttribute("data-abc-problem"));
    if (!p) return;
    var detail = [];
    if (p.status === "ac") {
      detail.push(fmtTime(p.time) + " に正解");
      if (p.penalty) detail.push("誤答 " + p.penalty);
      if (p.point) detail.push(p.point + " 点");
    } else if (p.verdict) {
      detail.push("最終提出 " + p.verdict);
    }
    var links = [el("a", { href: atcoder(record.id, "/tasks/" + p.task), text: "問題文" })];
    (p.editorials || []).forEach(function (id, k) {
      links.push(el("a", { href: atcoder(record.id, "/editorial/" + id),
        text: "公式解説" + (p.editorials.length > 1 ? k + 1 : "") }));
    });
    if (p.submission) links.push(el("a", { href: atcoder(record.id, "/submissions/" + p.submission), text: "コンテスト中の提出" }));
    if (p.upsolve_submission) links.push(el("a", { href: atcoder(record.id, "/submissions/" + p.upsolve_submission), text: "後で通した提出" }));
    box.className = "abc-problem-info";
    box.appendChild(el("span", { class: "abc-badge st-" + p.status, text: (STATUS[p.status] || STATUS.none).label }));
    if (p.difficulty != null) box.appendChild(diffView(p.difficulty, p.experimental, "難易度 "));
    if (detail.length) box.appendChild(el("span", { class: "abc-detail", text: detail.join(" / ") }));
    var nav = el("span", { class: "abc-plinks" });
    links.forEach(function (a, k) { if (k) nav.appendChild(document.createTextNode(" · ")); nav.appendChild(a); });
    box.appendChild(nav);
  }

  // ---------------------------------------------------------------- 描画

  function each(selector, fn) { Array.prototype.forEach.call(document.querySelectorAll(selector), fn); }
  each("[data-atcoder-summary]", renderSummary);
  each("[data-atcoder-table]", renderTable);
  each("[data-problem-info]", renderStubInfo);
  each("[data-abc-summary]", renderRecordSummary);
  each("[data-abc-problem]", renderRecordProblem);

  // 表示を足したぶん位置がずれるので,#C などで開いたときは見出しまでスクロールし直す
  function scrollToHash() {
    if (location.hash.length < 2) return;
    var target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (target) target.scrollIntoView();
  }
  if (record) {
    scrollToHash();
    if (document.readyState !== "complete") window.addEventListener("load", scrollToHash);
  }
})();
