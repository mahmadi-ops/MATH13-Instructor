/* ------------------------------------------------------------------ *
 * Keep inline formulas in one piece, as MathJax 3 did (Nov 2026).
 * MathJax 4 breaks long inline math across lines (so "n = n-hat A" can
 * split between n-hat and A), which the MATH 14 books, still on MathJax 3,
 * never do.  PreTeXt's module script assigns window.MathJax its options
 * after this file has run, so the option cannot simply be set here; this
 * setter adds it to those options as they are assigned.  It leaves
 * MathJax's own object (the one with a version) alone, and display
 * equations keep their line breaking.
 * ------------------------------------------------------------------ */
(function () {
  if ("MathJax" in window) return;
  var current;
  try {
    Object.defineProperty(window, "MathJax", {
      configurable: true,
      enumerable: true,
      get: function () { return current; },
      set: function (value) {
        if (value && typeof value === "object" && !value.version) {
          value.output = value.output || {};
          value.output.linebreaks = Object.assign({}, value.output.linebreaks, { inline: false });
        }
        current = value;
      }
    });
  } catch (e) { /* leave MathJax's defaults in place */ }
})();

/* ------------------------------------------------------------------ *
 * Print fallback for interactive PreFigure diagrams.
 *
 * Annotated PreFigure diagrams are embedded as an interactive "diagcess"
 * element whose SVG is injected by JavaScript at runtime, so it does not
 * render in the worksheet print / print-preview view. For each such diagram
 * we insert a static <img> (the non-diagcess SVG that PreFigure also
 * generates), hidden on screen and shown only in print (see custom.css).
 * ------------------------------------------------------------------ */
(function () {
  function addPrintFallbacks() {
    var els = document.querySelectorAll("div.ChemAccess-element[data-src]");
    els.forEach(function (el) {
      if (el.dataset.printFallbackAdded) return;
      var src = el.getAttribute("data-src");
      if (!src) return;
      var staticSrc = src.replace(/-diagcess\.svg$/, ".svg");
      if (staticSrc === src) return; // not a diagcess source; leave alone
      var img = document.createElement("img");
      img.src = staticSrc;
      img.alt = "";
      img.setAttribute("aria-hidden", "true");
      img.className = "prefigure-print-fallback";
      el.parentNode.insertBefore(img, el.nextSibling);
      el.dataset.printFallbackAdded = "1";
    });
  }

  /* ---------------------------------------------------------------- *
   * Render interactive PreFigure diagrams that arrive inside a knowl.
   *
   * Each page calls diagcess.Base.init() once, inline at the end of the
   * body, so diagcess only ever sees the ChemAccess elements present at
   * that moment. A figure revealed by clicking an <xref> link is fetched
   * afterwards by knowl.js, so its diagram never gets an SVG injected and
   * the reader is shown an empty box. Watch for these late arrivals and
   * initialize them.
   *
   * init() has no way to be scoped to a subtree: it reprocesses every
   * ChemAccess element in the document, re-rewriting the transformations
   * of SVGs that are already drawn. So for the duration of the call we
   * take the class off the elements diagcess has already claimed, leaving
   * only the new ones visible to it.
   * ---------------------------------------------------------------- */
  function initLateDiagrams() {
    if (typeof diagcess === "undefined" || !diagcess.Base || !diagcess.Base.molMap) return;

    var claimed = [];
    Object.keys(diagcess.Base.molMap).forEach(function (id) {
      var el = document.getElementById(id);
      if (el && el.classList.contains("ChemAccess-element")) {
        el.classList.remove("ChemAccess-element");
        claimed.push(el);
      }
    });

    var found = !!document.querySelector("div.ChemAccess-element");
    try {
      if (found) diagcess.Base.init();
    } finally {
      claimed.forEach(function (el) {
        el.classList.add("ChemAccess-element");
      });
    }
    if (found) addPrintFallbacks();
  }

  var pending = false;
  function scheduleLateDiagrams() {
    if (pending) return;
    pending = true;
    setTimeout(function () {
      pending = false;
      initLateDiagrams();
    }, 50);
  }

  function watchForLateDiagrams() {
    if (!window.MutationObserver) return;
    // diagcess appends a <div class="svg"> inside each element it draws, and
    // addPrintFallbacks appends an <img>; neither matches the selector below,
    // so handling a mutation cannot trigger another round.
    new MutationObserver(function (records) {
      for (var i = 0; i < records.length; i++) {
        var added = records[i].addedNodes;
        for (var j = 0; j < added.length; j++) {
          var node = added[j];
          if (node.nodeType !== 1) continue;
          if (
            (node.matches && node.matches("div.ChemAccess-element")) ||
            (node.querySelector && node.querySelector("div.ChemAccess-element"))
          ) {
            scheduleLateDiagrams();
            return;
          }
        }
      }
    }).observe(document.body, { childList: true, subtree: true });
  }

  function start() {
    addPrintFallbacks();
    watchForLateDiagrams();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();

/* ------------------------------------------------------------------ *
 * Let interactive iframes shrink to the reading column.
 *
 * PreTeXt writes a fixed pixel width and height into each interactive
 * iframe's inline style, so a 600px figure overflows the (narrower)
 * column and the reader has to scroll sideways to see all of it. Copy
 * that authored width:height onto the element as an aspect-ratio and tag
 * it, so custom.css can size it at 100% of the column with the shape the
 * figure was designed at. Re-runs for iframes that arrive inside knowls.
 * ------------------------------------------------------------------ */
(function () {
  function fitIframes(root) {
    var frames = (root || document).querySelectorAll(
      ".interactive-iframe-container iframe:not(.fits-column)"
    );
    frames.forEach(function (f) {
      var w = parseFloat(f.style.width), h = parseFloat(f.style.height);
      if (!w || !h) return;                     // not sized in px; leave alone
      f.style.aspectRatio = w + " / " + h;
      f.classList.add("fits-column");
    });
  }

  function start() {
    fitIframes(document);
    new MutationObserver(function () { fitIframes(document); })
      .observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();

/* ------------------------------------------------------------------ *
 * Keep the derivative-graph checkpoint sharp on high-density screens.
 *
 * AsyGL 1.02 renders embedded canvases in CSS pixels. Give these frames
 * a larger viewport and scale them back to their reading-column size;
 * the canvas then has enough pixels for the display, and the browser
 * maps pointer coordinates into the larger viewport for rotation.
 * ------------------------------------------------------------------ */
(function () {
  var selector = 'iframe.asymptote[src*="asymptote-pd-candidate-"]';

  function sharpenGraphs() {
    var scale = Math.min(4, Math.max(2, window.devicePixelRatio || 1));
    document.querySelectorAll(selector).forEach(function (frame) {
      if (frame.dataset.renderScale === String(scale)) return;
      frame.style.width = (100 * scale) + "%";
      frame.style.height = (100 * scale) + "%";
      frame.style.transformOrigin = "0 0";
      frame.style.transform = "scale(" + (1 / scale) + ")";
      frame.dataset.renderScale = String(scale);
    });
  }

  function start() {
    sharpenGraphs();
    window.addEventListener("resize", sharpenGraphs);
    new MutationObserver(function (records) {
      for (var i = 0; i < records.length; i++) {
        for (var j = 0; j < records[i].addedNodes.length; j++) {
          var node = records[i].addedNodes[j];
          if (node.nodeType === 1 &&
              (node.matches(selector) || node.querySelector(selector))) {
            sharpenGraphs();
            return;
          }
        }
      }
    }).observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();

/* ------------------------------------------------------------------ *
 * Reflow equations in Sections 4.1--4.4, 4.6 and 4.7, in Lagrange
 * Multipliers and on the Assignment 7 and 8 pages as the reading column
 * changes.
 * MathJax 4 can break long displays without shrinking their type. Reflow
 * after a solution opens as well: hidden knowls have no usable width
 * during the initial typesetting pass.
 * ------------------------------------------------------------------ */
(function () {
  var scope = document.querySelector(
    "#chapter-functions-several-variables, #chapter-limits-continuity, " +
    "#chapter-partial-derivatives, #chapter-chain-rule, " +
    "section[id^='sec-fsv-'], section[id^='sec-lim-'], " +
    "section[id^='sec-pd-'], section[id^='sec-cr-'], " +
    // the video summary of Section 4.5 (its chain-rule display is long)
    "#sec-dirderiv-video-summary, " +
    // Section 4.6 (tangent planes and differentials) and its subsections
    "#section-tangent-planes-differentials, section[id^='sec-tp-'], " +
    // Section 4.7 (extreme values), its subsections and the included
    // "Why the Second Derivative Test Works"
    "#section-extreme-values, #sec-local-extrema, #sec-saddle-example, " +
    "#sec-second-derivative-test, #sec-absolute-extrema, " +
    "#sec-equilibrium-stability, #sec-why-second-derivative-test, " +
    "#worksheet-assignment-7, #worksheet-assignment-8, " +
    "#section-lagrange-multipliers, section[id^='sec-lagrange-']"
  );
  if (!scope) return;
  var content = document.getElementById("ptx-content") || scope;
  content.classList.add("responsive-math");

  function start() {
    var mj = window.MathJax;
    if (!mj || !mj.startup || !mj.startup.promise) return;
    mj.startup.promise.then(function () {
      var output = mj.startup.output;
      var doc = mj.startup.document;
      if (!output || !doc || typeof doc.rerenderPromise !== "function") return;
      var originalAlign = output.options.displayAlign;
      var lastSize = "";
      var timer;
      var force = false;

      function reflow(forced) {
        var style = getComputedStyle(content);
        var width = content.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
        var size = Math.round(width) + ":" + style.fontSize + ":" + style.fontFamily;
        if (!forced && size === lastSize) return;
        lastSize = size;
        output.options.displayOverflow = "linebreak";
        output.options.displayAlign = width < 600 ? "left" : originalAlign;
        var fontsReady = document.fonts ? document.fonts.ready : Promise.resolve();
        // Restart at METRICS (110) to replace cached reading-column widths.
        fontsReady.then(function () { return doc.rerenderPromise(110); }).catch(function (error) {
          console.warn("Could not reflow equations", error);
        });
      }

      function schedule(forced) {
        force = force || forced;
        clearTimeout(timer);
        timer = setTimeout(function () {
          var requested = force;
          force = false;
          reflow(requested);
        }, 120);
      }

      reflow(true);
      window.addEventListener("resize", function () { schedule(false); });
      if (window.ResizeObserver) {
        new ResizeObserver(function () { schedule(false); }).observe(content);
      }
      document.addEventListener("toggle", function (event) {
        var detail = event.target;
        if (detail.open && scope.contains(detail) && detail.querySelector("mjx-container")) {
          schedule(true);
        }
      }, true);
    }).catch(function (error) {
      console.warn("Could not initialize equation reflow", error);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();

/* ------------------------------------------------------------------ *
 * Floating Socratic AI tutor for the assignment pages.
 *
 * Ported from the MATH 14 book (mahmadi-ops/MATH-14, assets/custom.js),
 * where this widget is maintained, by way of the skeletal-notes book. On
 * each of the ten assignment pages (worksheet-assignment-1 ... -10) this
 * adds a chat bubble fixed to the
 * lower-right corner. Opening it loads external/gemini-tutor.html in a
 * panel that stays in place as the student scrolls. The page's exercise
 * STATEMENTS -- never the solutions, and never the answer-checking data
 * Runestone embeds in <script> tags -- are harvested before MathJax
 * typesets them, so the raw \( ... \) LaTeX is intact, and handed to the
 * tutor by postMessage so it knows every problem on the page.
 *
 * The four review problem sets (worksheet-review-problems-N) are left
 * alone on purpose: those are practice for the exams, where the student
 * is on their own.
 * ------------------------------------------------------------------ */
(function () {
  var page = window.location.pathname.split("/").pop() || "";
  if (page.indexOf("worksheet-assignment") !== 0) return;
  var articles = document.querySelectorAll("article.exercise");
  if (!articles.length) return;

  /* Solutions are shown in this book, inside a born-hidden knowl whose
   * content sits in the page. Strip every one of them (and the knowl
   * payloads) before anything is handed over: the tutor must not be able
   * to read the answer it is refusing to give. Answer <input> boxes have
   * no text content, so each is replaced by a visible "___" blank. */
  function clean(el) {
    var c = el.cloneNode(true);
    c.querySelectorAll(
      ".solutions, .solution, .hint, .answer, .autopermalink, .knowl-output, .hide-solutions-options, iframe, script, style"
    ).forEach(function (n) { n.remove(); });
    c.querySelectorAll("input").forEach(function (n) {
      n.replaceWith(document.createTextNode(" ___ "));
    });
    return c.textContent.replace(/\s+/g, " ").trim();
  }

  var exercises = [];
  articles.forEach(function (a) {
    var heading = a.querySelector(".heading");
    // A heading reads "7 ." or "5 . True or False.": the number and its
    // period are separate elements, so cleaning leaves a space between them.
    // Close that up, drop the trailing period, and where nothing but the
    // number is left -- most of this book's problems are untitled -- say
    // "Problem 7", since the tutor's picker shows the label out of context.
    var label = heading ? clean(heading) : "Problem";
    label = label.replace(/^(\d+)\s*\./, "$1.").replace(/\s*\.$/, "");
    if (/^\d+$/.test(label)) label = "Problem " + label;
    var body = a.cloneNode(true);
    var h = body.querySelector(".heading");
    if (h) h.remove();
    exercises.push({ label: label, text: clean(body) });
  });

  var sectionHeading = document.querySelector("section .heading .title");
  var context = {
    type: "math13-exercises",
    // The widget lives in an iframe, so its own location is the widget
    // file; tell it which page of the book it is serving.
    page: page,
    section: sectionHeading ? sectionHeading.textContent.trim() : document.title,
    exercises: exercises,
  };

  /* When a student is stuck on how to begin, the most useful thing the
   * tutor can do is send them to a worked example -- but it can only name
   * one if it knows which exist. The introduction at the top of each
   * assignment links the sections the assignment draws on, so read those
   * and hand the list of their examples over with the problems.
   *
   * This book chunks one level deeper than MATH 14 does: a section page
   * is a shell whose subsections each live on their own page, and that is
   * where the examples actually are. So the walk is two deep -- the linked
   * section page, then the subsection pages it lists -- and an example
   * found below a section is reported under that section's title, which
   * is how a student would look it up. Subsection pages here are named
   * both "sec-..." and "subsec-..." (the skeletal book uses "subsec-"
   * alone), so both prefixes count as children of a section. Everything
   * is same-origin and already linked from this page; anything that fails
   * is skipped, and the tutor then falls back to naming the section.
   */
  // A ceiling on the walk, not a design parameter: the fan-out is really
  // bounded by the book (a few linked sections, each with a handful of
  // subsections), and the heaviest assignment reaches about forty. This is
  // here so a future restructuring cannot turn one page load into a crawl.
  var MAX_FETCHES = 80;

  function harvestExamples(done) {
    var links = Array.prototype.slice.call(document.querySelectorAll(
      "section.introduction a.internal"
    )).filter(function (a) {
      var href = a.getAttribute("href") || "";
      return href && href.indexOf("#") !== 0 && /\.html$/.test(href);
    });
    if (!links.length || typeof fetch !== "function") return done([]);

    var found = [];
    var visited = {};
    var budget = MAX_FETCHES;
    var pending = 0;
    var finished = false;

    function settle() {
      if (finished || pending) return;
      finished = true;
      // Fetches finish in whatever order they finish; the tutor should see
      // them in the order the book presents them.
      found.sort(function (a, b) {
        return a.number.localeCompare(b.number, undefined, { numeric: true });
      });
      done(found);
    }

    // Which links on a fetched page are part of the division it presents,
    // as opposed to cross-references pointing off into the rest of the book.
    // A chapter shell lists its sections; a section shell lists its
    // subsections; a subsection page is the bottom, and every internal link
    // on it is a cross-reference, so the walk stops there. Keying this off
    // the page's own division class is what keeps the walk inside the
    // section the assignment actually linked -- following any "subsec-"
    // link found anywhere would drag in half the book, mislabelled.
    function childPrefixes(division) {
      if (!division) return [];
      if (division.classList.contains("chapter")) return ["sec-"];
      if (division.classList.contains("section")) return ["sec-", "subsec-"];
      return [];
    }

    // "section" is the human-readable name of the division the assignment's
    // introduction linked -- a section, or sometimes a whole chapter -- and
    // it is carried down as the walk descends, because that is the name a
    // student would look the example up under.
    function visit(href, section) {
      if (visited[href] || budget <= 0) return;
      visited[href] = true;
      budget--;
      pending++;
      fetch(href)
        .then(function (r) { return r.ok ? r.text() : ""; })
        .then(function (html) {
          if (!html) return;
          var doc = new DOMParser().parseFromString(html, "text/html");
          // Scope every query to <main>: the fetched page also carries the
          // whole book's table of contents in its sidebar, and querying the
          // document would walk all of it.
          var body = doc.querySelector("main") || doc;
          // Headings sit at whatever level the division nests to, so match
          // on the class rather than the tag. "example-like" is a family,
          // so carry the type across instead of assuming every one of them
          // is an Example.
          body.querySelectorAll(".example-like .heading").forEach(function (h) {
            var number = h.querySelector(".codenumber");
            var title = h.querySelector(".title");
            var type = h.querySelector(".type");
            if (!number) return;
            found.push({
              type: type ? type.textContent.trim() : "Example",
              number: number.textContent.trim(),
              title: title ? title.textContent.trim().replace(/\.\s*$/, "") : "",
              section: section,
            });
          });
          // Descend into the pages this one is the shell for.
          var prefixes = childPrefixes(body.querySelector(".ptx-content > section"));
          if (prefixes.length) {
            body.querySelectorAll("a.internal").forEach(function (a) {
              var next = a.getAttribute("href") || "";
              var isChild = prefixes.some(function (p) { return next.indexOf(p) === 0; });
              if (isChild && /\.html$/.test(next)) {
                visit(next, section);
              }
            });
          }
        })
        .catch(function () {})
        .then(function () {
          pending--;
          settle();
        });
    }

    links.forEach(function (link) {
      // The link's title attribute reads "Section 4.6: Extreme Values and
      // Saddle Points", which is exactly how a student would look it up.
      var section = link.getAttribute("title") || link.textContent.trim();
      visit(link.getAttribute("href"), section);
    });
    settle();   // nothing to wait for, if every link was a duplicate
  }

  /* Build the bubble + panel. */
  var fab = document.createElement("button");
  fab.id = "m13-tutor-fab";
  fab.type = "button";
  fab.setAttribute("aria-label", "Open the AI tutor");
  fab.innerHTML = "&#127891; Tutor";

  var panel = document.createElement("div");
  panel.id = "m13-tutor-panel";
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", "Socratic AI tutor");
  panel.innerHTML =
    '<div id="m13-tutor-bar">' +
    "<span>Socratic tutor &mdash; hints, never answers</span>" +
    '<button type="button" id="m13-tutor-min" aria-label="Minimize">&#8211;</button>' +
    "</div>";
  var frame = null;

  // The examples arrive over the network, so the list may be ready before
  // or after the student opens the panel. Send whatever exists when the
  // widget loads, and send again if the list lands later; the widget keeps
  // the most recent context it is handed.
  var frameReady = false;
  function sendContext() {
    if (frameReady) frame.contentWindow.postMessage(context, "*");
  }
  harvestExamples(function (examples) {
    context.examples = examples;
    sendContext();
  });

  function openPanel() {
    if (!frame) {
      frame = document.createElement("iframe");
      frame.id = "m13-tutor-frame";
      frame.src = "external/gemini-tutor.html";
      frame.addEventListener("load", function () {
        frameReady = true;
        sendContext();
      });
      panel.appendChild(frame);
    }
    panel.classList.add("m13-open");
    fab.style.display = "none";
    try { localStorage.setItem("math13-tutor-open", "1"); } catch (e) {}
  }
  function closePanel() {
    panel.classList.remove("m13-open");
    fab.style.display = "";
    try { localStorage.setItem("math13-tutor-open", "0"); } catch (e) {}
  }

  fab.addEventListener("click", openPanel);
  panel.querySelector("#m13-tutor-min").addEventListener("click", closePanel);

  document.body.appendChild(fab);
  document.body.appendChild(panel);

  var wasOpen = false;
  try { wasOpen = localStorage.getItem("math13-tutor-open") === "1"; } catch (e) {}
  if (wasOpen) openPanel();

  // First visit only: pulse the button twice so new students notice it,
  // then never again on this browser.
  try {
    if (!wasOpen && !localStorage.getItem("math13-tutor-seen")) {
      localStorage.setItem("math13-tutor-seen", "1");
      setTimeout(function () {
        fab.classList.add("m13-pulse");
        fab.addEventListener("animationend", function () {
          fab.classList.remove("m13-pulse");
        }, { once: true });
      }, 900);
    }
  } catch (e) {}
})();

/* ==================================================================
 * Full-screen support for the interactive figures.
 *
 * Each interactive page (assets/*.html, embedded by PreTeXt as an
 * <iframe> without an allowfullscreen attribute) carries a small
 * full-screen button that cannot call requestFullscreen itself: the
 * iframe has no fullscreen permission. Instead the button posts
 * {type: "m13-fullscreen-toggle"} to this, the parent page, which finds
 * the iframe the message came from and toggles it.
 *
 * The Fullscreen API cannot always do that. iPhones (every browser on
 * iOS) have it for video only, older Safari has it only under a webkit
 * prefix, and Safari may refuse a request made after a click inside the
 * iframe rather than on this page. Whenever the API is missing or the
 * request is refused, the iframe is instead pinned over the whole window
 * (class m13-pseudo-fs) until the same button is pressed again, or Escape.
 * ================================================================== */
(function () {
  "use strict";
  var pinned = null;      // the iframe pinned over the window, if any

  var css = document.createElement("style");
  css.textContent =
    "iframe.m13-pseudo-fs, .interactive-iframe-container iframe.fits-column.m13-pseudo-fs {" +
    " position: fixed !important; top: 0 !important; left: 0 !important;" +
    " width: 100vw !important; height: 100vh !important; height: 100dvh !important;" +
    " max-width: none !important; max-height: none !important;" +
    " aspect-ratio: auto !important; margin: 0 !important; border: 0 !important;" +
    " transform: none !important; z-index: 2147483646 !important;" +
    " background: #fff !important; }" +
    "html.m13-pseudo-fs-open, html.m13-pseudo-fs-open body { overflow: hidden !important; }";
  document.head.appendChild(css);

  function nativeElement() {
    return document.fullscreenElement || document.webkitFullscreenElement || null;
  }

  function exitNative() {
    if (document.exitFullscreen) document.exitFullscreen();
    else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
  }

  function pin(frame) {
    if (nativeElement()) return;          // the real full screen came after all
    pinned = frame;
    frame.classList.add("m13-pseudo-fs");
    document.documentElement.classList.add("m13-pseudo-fs-open");
  }

  function unpin() {
    if (!pinned) return;
    pinned.classList.remove("m13-pseudo-fs");
    document.documentElement.classList.remove("m13-pseudo-fs-open");
    pinned = null;
  }

  function enter(frame) {
    var request = frame.requestFullscreen || frame.webkitRequestFullscreen;
    if (!request) { pin(frame); return; }
    var settled = false;
    function refused() { if (!settled) { settled = true; pin(frame); } }
    try {
      var p = request.call(frame);
      if (p && typeof p.then === "function") {
        p.then(function () { settled = true; }, refused);
      }
    } catch (e) {
      refused();
      return;
    }
    // The prefixed call returns nothing and may fail silently: check.
    setTimeout(function () {
      if (nativeElement() === frame) settled = true;
      else refused();
    }, 1000);
  }

  ["fullscreenerror", "webkitfullscreenerror"].forEach(function (name) {
    document.addEventListener(name, function (ev) {
      if (ev.target && ev.target.tagName === "IFRAME") pin(ev.target);
    });
  });
  ["fullscreenchange", "webkitfullscreenchange"].forEach(function (name) {
    document.addEventListener(name, function () { if (nativeElement()) unpin(); });
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") unpin();
  });

  window.addEventListener("message", function (ev) {
    var d = ev.data;
    if (!d || d.type !== "m13-fullscreen-toggle") return;
    if (nativeElement()) { exitNative(); return; }
    if (pinned) { unpin(); return; }
    var frames = document.getElementsByTagName("iframe");
    for (var i = 0; i < frames.length; i++) {
      if (frames[i].contentWindow === ev.source) { enter(frames[i]); return; }
    }
  });
})();

/* ------------------------------------------------------------------ *
 * "Book PDF" button in the navigation bar, and on the pages of a section
 * a "Section PDF" button before it (see addSectionButton below).
 *
 * Added in Dec 2026, copied from the Winter skeletal notes so
 * the two books offer their PDFs the same way. PreTeXt has no built-in link
 * to the PDF, so we add one to the navbar, styled with the theme's own
 * .button classes so it matches Contents / Search / Prev-Up-Next.
 *
 * scripts/build-site.sh puts the PDF next to the HTML pages, and every
 * chunked page of this book sits at the root of the output directory, so a
 * bare relative href resolves from all of them. The icon is inline SVG rather
 * than a Material Symbols codepoint so it cannot come out as tofu if the icon
 * font is unavailable.
 * ------------------------------------------------------------------ */
(function () {
  var PDF_HREF = "math13-course-notes.pdf";
  var PDF_TITLE =
    "Download the whole book as a PDF, to print or annotate — updated " +
    "whenever new notes are posted";

  function addPdfButton() {
    var contents = document.querySelector("#ptx-navbar .ptx-navbar-contents");
    if (!contents) return;
    if (contents.querySelector(".pdf-button")) return;

    var a = document.createElement("a");
    a.className = "pdf-button button";
    a.href = PDF_HREF;
    a.title = PDF_TITLE;
    // Open in a new tab so a reader who is midway through a section does not
    // lose their place to the browser's PDF viewer.
    a.target = "_blank";
    a.rel = "noopener";

    var icon = document.createElement("span");
    icon.className = "icon";
    icon.setAttribute("aria-hidden", "true");
    icon.innerHTML =
      '<svg viewBox="0 0 24 24" width="18" height="18" focusable="false" ' +
      'aria-hidden="true"><path fill="currentColor" d="M6 2h7l5 5v13a2 2 0 0 ' +
      '1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm6.5 1.5V8H17l-4.5-4.5zM12 10.5' +
      'a.75.75 0 0 0-.75.75v3.19l-1.22-1.22a.75.75 0 1 0-1.06 1.06l2.5 2.5a' +
      '.75.75 0 0 0 1.06 0l2.5-2.5a.75.75 0 1 0-1.06-1.06l-1.22 1.22v-3.19' +
      'a.75.75 0 0 0-.75-.75z"/></svg>';

    var name = document.createElement("span");
    name.className = "name";
    name.textContent = "Book PDF";

    a.appendChild(icon);
    a.appendChild(name);

    // Sit just before the Prev/Up/Next group, which is pinned to the right
    // (and so after the section button, whichever of the two arrives first).
    var tree = contents.querySelector(".treebuttons");
    if (tree) {
      contents.insertBefore(a, tree);
    } else {
      contents.appendChild(a);
    }
  }

  /* "Section PDF" button, on the pages of the notes' sections.
   *
   * scripts/split_section_pdfs.py cuts the book PDF into one file per section
   * and writes section-pdfs/sections.json, which maps every page of a section
   * (its subsections are pages of their own) to that section's file. A page
   * the map does not list -- a worksheet, the preface -- gets no button.
   * Below 800px the navbar shows icons only, so this button keeps a short
   * label, the section number, to tell it apart from the book button.
   */
  var SECTION_MAP = "section-pdfs/sections.json";

  function addSectionButton(entry) {
    var contents = document.querySelector("#ptx-navbar .ptx-navbar-contents");
    if (!contents || contents.querySelector(".section-pdf-button")) return;

    var a = document.createElement("a");
    a.className = "pdf-button section-pdf-button button";
    a.href = entry.pdf;
    a.title =
      "Download Section " + entry.number + ", " + entry.title +
      ", as a PDF (" + entry.pages + (entry.pages === 1 ? " page" : " pages") +
      "), to print or annotate";
    a.target = "_blank";
    a.rel = "noopener";

    var icon = document.createElement("span");
    icon.className = "icon";
    icon.setAttribute("aria-hidden", "true");
    icon.innerHTML =
      '<svg viewBox="0 0 24 24" width="18" height="18" focusable="false" ' +
      'aria-hidden="true"><path fill="currentColor" d="M6 2h7l5 5v13a2 2 0 0 ' +
      '1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm6.5 1.5V8H17l-4.5-4.5zM12 10.5' +
      'a.75.75 0 0 0-.75.75v3.19l-1.22-1.22a.75.75 0 1 0-1.06 1.06l2.5 2.5a' +
      '.75.75 0 0 0 1.06 0l2.5-2.5a.75.75 0 1 0-1.06-1.06l-1.22 1.22v-3.19' +
      'a.75.75 0 0 0-.75-.75z"/></svg>';

    var name = document.createElement("span");
    name.className = "name";
    name.textContent = "Section PDF";

    var short = document.createElement("span");
    short.className = "short";
    short.textContent = entry.number;

    a.appendChild(icon);
    a.appendChild(name);
    a.appendChild(short);

    var book = contents.querySelector(".pdf-button:not(.section-pdf-button)");
    var tree = contents.querySelector(".treebuttons");
    if (book) {
      contents.insertBefore(a, book);
    } else if (tree) {
      contents.insertBefore(a, tree);
    } else {
      contents.appendChild(a);
    }
  }

  function addSectionButtonIfPresent() {
    if (window.location.protocol === "file:" || typeof fetch !== "function") return;
    var page = window.location.pathname.split("/").pop() || "index.html";
    try {
      page = decodeURIComponent(page);
    } catch (e) {
      /* leave it as it is */
    }
    fetch(SECTION_MAP)
      .then(function (r) {
        return r.ok ? r.json() : null;
      })
      .then(function (map) {
        if (map && map[page]) addSectionButton(map[page]);
      })
      .catch(function () {
        /* no section PDFs built: leave the navbar as it was */
      });
  }

  /* Only offer the button if the PDF is actually there.
   *
   * The deployed site always has it, because scripts/build-site.sh puts it
   * beside the HTML. A local `pretext build web` on its own does not, and a
   * visible link that 404s is worse than no link, so ask before showing.
   *
   * fetch() cannot read file:// URLs (the browser blocks it as cross-origin),
   * so when the page has been opened straight off disk there is no way to
   * check; show the button rather than hide it wrongly.
   */
  function addPdfButtonIfPresent() {
    if (window.location.protocol === "file:" || typeof fetch !== "function") {
      addPdfButton();
      return;
    }
    fetch(PDF_HREF, { method: "HEAD" })
      .then(function (r) {
        if (r.ok) addPdfButton();
      })
      .catch(function () {
        /* offline, or no PDF built: leave the navbar as it was */
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", addPdfButtonIfPresent);
    document.addEventListener("DOMContentLoaded", addSectionButtonIfPresent);
  } else {
    addPdfButtonIfPresent();
    addSectionButtonIfPresent();
  }
})();
