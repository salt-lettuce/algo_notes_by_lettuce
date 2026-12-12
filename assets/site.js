// ヘッダー・サイドバー・パンくず・子ページ一覧を生成する
(function () {
  "use strict";

  var NAV = window.NAV_DATA || [];
  var body = document.body;
  var ROOT = body.getAttribute("data-root") || "./";
  var PATH = body.getAttribute("data-path") || "";
  var HLJS = "https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/";

  // ---- 記録を書いた ABC の各コンテスト(abc/abcNNN/)を AtCoder の下に追加(assets/abc-data.js) ----
  if (window.ABC_DATA) {
    NAV.forEach(function (node) {
      if (node.path !== "atcoder/") return;
      node.children = window.ABC_DATA.slice()
        .sort(function (a, b) { return b.number - a.number; })
        .map(function (c) { return { title: "ABC " + c.number, path: "abc/" + c.id + "/", desc: c.date }; });
    });
  }

  function store(key, value) {
    try {
      if (value === undefined) return localStorage.getItem(key);
      localStorage.setItem(key, value);
    } catch (e) { return null; }
  }

  function el(tag, attrs, children) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) {
      if (k === "text") e.textContent = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    (children || []).forEach(function (c) { if (c) e.appendChild(c); });
    return e;
  }

  // ---- ページの検索 ----
  function findTrail(nodes, path, trail) {
    for (var i = 0; i < nodes.length; i++) {
      var t = trail.concat([nodes[i]]);
      if (nodes[i].path === path) return t;
      if (nodes[i].children) {
        var r = findTrail(nodes[i].children, path, t);
        if (r) return r;
      }
    }
    return null;
  }
  var trail = findTrail(NAV, PATH, []) || [];
  // nav-data.js に無いページ(AtCoder の各問題など)は,パスが一致する一番近い親の下に置く
  var extra = null;
  if (!trail.length && PATH) {
    var parent = PATH;
    while (!trail.length && (parent = parent.replace(/[^\/]+\/$/, ""))) {
      trail = findTrail(NAV, parent, []) || [];
    }
    var h1 = body.querySelector("h1");
    if (trail.length) extra = h1 ? h1.textContent : document.title;
  }
  var current = trail[trail.length - 1];

  // ---- テーマ ----
  var hlLight = el("link", { rel: "stylesheet", href: HLJS + "styles/github.min.css" });
  var hlDark = el("link", { rel: "stylesheet", href: HLJS + "styles/github-dark.min.css" });
  document.head.appendChild(hlLight);
  document.head.appendChild(hlDark);

  function applyTheme(theme) {
    if (theme) document.documentElement.setAttribute("data-theme", theme);
    else document.documentElement.removeAttribute("data-theme");
    var dark = theme === "dark" ||
      (!theme && window.matchMedia("(prefers-color-scheme: dark)").matches);
    hlLight.disabled = dark;
    hlDark.disabled = !dark;
  }
  applyTheme(store("theme"));

  // ---- 本文を main に移す ----
  var main = el("main", { class: "content" });
  Array.prototype.slice.call(body.childNodes).forEach(function (n) {
    if (n.nodeName !== "SCRIPT") main.appendChild(n);
  });

  // ---- ヘッダー ----
  var menuBtn = el("button", { class: "icon-btn", "aria-label": "サイドバーを開閉", text: "☰" });
  var themeBtn = el("button", { class: "icon-btn", "aria-label": "テーマ切替", text: "◐" });
  var header = el("header", { class: "site-header" }, [
    menuBtn,
    el("a", { class: "site-title", href: ROOT }, [
      el("img", { class: "site-logo", src: ROOT + "assets/icon.svg", alt: "" }),
      document.createTextNode("Algorithm Notes")
    ]),
    el("span", { class: "spacer" }),
    themeBtn
  ]);

  // ---- サイドバー ----
  function buildTree(nodes) {
    var ul = el("ul");
    nodes.forEach(function (node) {
      var li = el("li");
      var row = el("div", { class: "nav-row" });
      var hasKids = node.children && node.children.length;
      var key = "open:" + node.path;
      var open = trail.indexOf(node) !== -1 || store(key) === "1";
      if (hasKids) {
        var tog = el("button", { class: "nav-toggle", "aria-label": "折りたたみ", text: "▸" });
        tog.addEventListener("click", function () {
          var isOpen = li.classList.toggle("open");
          store(key, isOpen ? "1" : "0");
        });
        row.appendChild(tog);
      } else {
        row.appendChild(el("span", { class: "nav-toggle-pad" }));
      }
      var a = el("a", { href: ROOT + node.path, text: node.title });
      if (node === current) a.className = "current";
      row.appendChild(a);
      li.appendChild(row);
      if (hasKids) {
        if (open) li.classList.add("open");
        li.appendChild(buildTree(node.children));
      }
      ul.appendChild(li);
    });
    return ul;
  }
  var sidebar = el("nav", { class: "sidebar" }, [buildTree(NAV)]);

  // ---- パンくず ----
  if (trail.length) {
    var bc = el("nav", { class: "breadcrumb" }, [el("a", { href: ROOT, text: "トップ" })]);
    trail.forEach(function (node, i) {
      bc.appendChild(el("span", { class: "sep", text: "/" }));
      bc.appendChild(i === trail.length - 1 && !extra
        ? el("span", { text: node.title })
        : el("a", { href: ROOT + node.path, text: node.title }));
    });
    if (extra) {
      bc.appendChild(el("span", { class: "sep", text: "/" }));
      bc.appendChild(el("span", { text: extra }));
    }
    main.insertBefore(bc, main.firstChild);
  }

  // ---- 子ページ一覧 ----
  var kids = PATH === "" ? NAV : (current && current.children) || [];
  Array.prototype.forEach.call(main.querySelectorAll("[data-children]"), function (box) {
    box.className = "cards";
    kids.forEach(function (node) {
      box.appendChild(el("a", { class: "card", href: ROOT + node.path }, [
        el("strong", { text: node.title }),
        node.desc ? el("span", { text: node.desc }) : null
      ]));
    });
  });

  var layout = el("div", { class: "layout" }, [sidebar, main]);
  body.insertBefore(layout, body.firstChild);
  body.insertBefore(header, layout);

  // ---- サイドバー開閉 ----
  var narrow = window.matchMedia("(max-width: 800px)");
  function setSidebar(open) {
    body.classList.toggle("sidebar-closed", !open);
  }
  setSidebar(narrow.matches ? false : store("sidebar") !== "0");
  menuBtn.addEventListener("click", function () {
    var open = body.classList.contains("sidebar-closed");
    setSidebar(open);
    if (!narrow.matches) store("sidebar", open ? "1" : "0");
  });
  main.addEventListener("click", function () {
    if (narrow.matches) setSidebar(false);
  });

  themeBtn.addEventListener("click", function () {
    var dark = document.documentElement.getAttribute("data-theme") === "dark" ||
      (!document.documentElement.getAttribute("data-theme") &&
        window.matchMedia("(prefers-color-scheme: dark)").matches);
    var next = dark ? "light" : "dark";
    store("theme", next);
    applyTheme(next);
  });

  // ---- タブ: <div class="tabs"><div class="tab" data-label="名前">…</div>…</div> ----
  Array.prototype.forEach.call(main.querySelectorAll(".tabs"), function (box) {
    var tabs = Array.prototype.filter.call(box.children, function (c) { return c.classList.contains("tab"); });
    var bar = el("div", { class: "tab-bar", role: "tablist" });
    var buttons = tabs.map(function (tab, i) {
      var b = el("button", { type: "button", role: "tab", text: tab.getAttribute("data-label") || "タブ" + (i + 1) });
      b.addEventListener("click", function () { select(i); });
      bar.appendChild(b);
      return b;
    });
    function select(i) {
      tabs.forEach(function (tab, j) { tab.hidden = i !== j; });
      buttons.forEach(function (b, j) {
        b.classList.toggle("active", i === j);
        b.setAttribute("aria-selected", i === j ? "true" : "false");
      });
    }
    box.insertBefore(bar, box.firstChild);
    select(0);
  });

  // ---- コピーボタン(出力欄以外のコード) ----
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (resolve, reject) {
      var ta = el("textarea", { readonly: "", style: "position:fixed;top:-1000px" });
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { /* 失敗扱い */ }
      document.body.removeChild(ta);
      ok ? resolve() : reject();
    });
  }
  Array.prototype.forEach.call(main.querySelectorAll("pre:not(.output) > code"), function (code) {
    var pre = code.parentNode;
    var btn = el("button", { type: "button", class: "copy-btn", "aria-label": "コードをコピー", text: "copy" });
    var timer;
    btn.addEventListener("click", function () {
      copyText(code.textContent).then(function () {
        btn.textContent = "copied!";
        btn.classList.add("done");
      }, function () {
        btn.textContent = "failed";
      });
      clearTimeout(timer);
      timer = setTimeout(function () {
        btn.textContent = "copy";
        btn.classList.remove("done");
      }, 1500);
    });
    pre.classList.add("has-copy");
    pre.appendChild(btn);
  });

  // ---- コードの色付け ----
  if (document.querySelector("pre code")) {
    var hl = el("script", { src: HLJS + "highlight.min.js" });
    hl.onload = function () { window.hljs.highlightAll(); };
    document.head.appendChild(hl);
  }

  // ---- 図 ----
  if (document.querySelector("[data-diagram]")) {
    document.body.appendChild(el("script", { src: ROOT + "assets/diagram.js" }));
  }

  // ---- AtCoder の成績表・記録(assets/atcoder.js の冒頭を参照) ----
  if (document.querySelector("[data-atcoder-table], [data-problem-info], [data-abc-summary], [data-abc-problem]")) {
    document.body.appendChild(el("script", { src: ROOT + "assets/atcoder.js" }));
  }

  // ---- 数式 ----
  window.MathJax = {
    tex: { inlineMath: [["$", "$"], ["\\(", "\\)"]] },
    options: {
      skipHtmlTags: ["script", "noscript", "style", "textarea", "pre", "code"],
      ignoreHtmlClass: "mathjax_ignore|diagram"  // 図の中の $ (番兵など)を数式扱いしない
    }
  };
  if (/\$|\\\(/.test(main.textContent)) {
    document.head.appendChild(el("script", {
      src: "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-mml-chtml.js", async: ""
    }));
  }
})();
