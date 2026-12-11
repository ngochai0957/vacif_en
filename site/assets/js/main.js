/* VaciF English — lightweight vanilla JS (no dependencies) */
(function () {
  "use strict";
  var doc = document, body = doc.body;

  /* Sticky header shadow + back-to-top */
  var header = doc.querySelector(".site-header");
  var toTop = doc.querySelector(".to-top");
  function onScroll() {
    var y = window.scrollY;
    if (header) header.classList.toggle("is-scrolled", y > 10);
    if (toTop) toTop.classList.toggle("is-visible", y > 600);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* Mobile navigation */
  var toggle = doc.querySelector(".nav-toggle");
  var mq = window.matchMedia("(max-width: 960px)");
  function setNav(open) {
    body.classList.toggle("nav-open", open);
    if (toggle) {
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    }
  }
  if (toggle) toggle.addEventListener("click", function () { setNav(!body.classList.contains("nav-open")); });
  doc.querySelectorAll(".has-mega > .nav__link").forEach(function (link) {
    link.addEventListener("click", function (e) {
      if (!mq.matches) return;            // desktop: normal link, hover opens menu
      e.preventDefault();
      var li = link.parentElement, open = !li.classList.contains("is-open");
      li.classList.toggle("is-open", open);
      link.setAttribute("aria-expanded", String(open));
    });
  });
  doc.querySelectorAll('.nav a[href^="#"], .nav__mobile-cta a').forEach(function (a) {
    a.addEventListener("click", function () { setNav(false); });
  });
  doc.addEventListener("keydown", function (e) { if (e.key === "Escape") setNav(false); });
  mq.addEventListener && mq.addEventListener("change", function () { setNav(false); });

  /* Tabs: [data-tabs] > .tabs__list > .tabs__btn[aria-controls] + .tabs__panel */
  doc.querySelectorAll("[data-tabs]").forEach(function (root) {
    var btns = Array.prototype.slice.call(root.querySelectorAll(".tabs__btn"));
    function show(i, focus) {
      btns.forEach(function (b, j) {
        var on = i === j, panel = doc.getElementById(b.getAttribute("aria-controls"));
        b.setAttribute("aria-selected", String(on));
        b.tabIndex = on ? 0 : -1;
        if (panel) panel.hidden = !on;
      });
      if (focus) btns[i].focus();
    }
    btns.forEach(function (b, i) {
      b.setAttribute("role", "tab");
      b.addEventListener("click", function () { show(i); });
      b.addEventListener("keydown", function (e) {
        var k = e.key, n = btns.length;
        if (k === "ArrowRight" || k === "ArrowDown") { e.preventDefault(); show((i + 1) % n, true); }
        if (k === "ArrowLeft" || k === "ArrowUp") { e.preventDefault(); show((i - 1 + n) % n, true); }
      });
    });
    var start = btns.findIndex(function (b) { return b.getAttribute("aria-selected") === "true"; });
    show(start < 0 ? 0 : start);
  });

  /* Animated counters: <span data-count="18">18</span> */
  function animateCount(el) {
    var target = parseFloat(el.getAttribute("data-count")), dur = 900, t0 = null;
    function step(t) {
      if (!t0) t0 = t;
      var p = Math.min((t - t0) / dur, 1), eased = 1 - Math.pow(1 - p, 3);
      var val = Math.max(1, Math.round(target * eased));
      el.textContent = val.toLocaleString("en-US");
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  /* Reveal on scroll */
  var reveals = doc.querySelectorAll(".reveal, [data-count]");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var el = en.target;
        if (el.hasAttribute("data-count")) animateCount(el);
        else el.classList.add("is-visible");
        io.unobserve(el);
      });
    }, { threshold: 0.15, rootMargin: "0px 0px -40px 0px" });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) {
      el.classList.add("is-visible");
      if (el.hasAttribute("data-count")) el.textContent = el.getAttribute("data-count");
    });
  }

  /* Duplicate marquee track for seamless loop */
  doc.querySelectorAll(".marquee__track").forEach(function (track) {
    Array.prototype.slice.call(track.children).forEach(function (item) {
      var c = item.cloneNode(true); c.setAttribute("aria-hidden", "true"); track.appendChild(c);
    });
  });

  /* Partner category filter */
  doc.querySelectorAll("[data-filter-bar]").forEach(function (bar) {
    var grid = bar.nextElementSibling;
    if (!grid) return;
    var btns = bar.querySelectorAll("[data-filter]");
    btns.forEach(function (b) {
      b.addEventListener("click", function () {
        var cat = b.getAttribute("data-filter");
        btns.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
        grid.querySelectorAll("[data-cat]").forEach(function (card) {
          card.hidden = cat !== "all" && card.getAttribute("data-cat") !== cat;
        });
      });
    });
  });

  /* Product catalog spec dialog */
  doc.querySelectorAll("[data-catalog]").forEach(function (root) {
    var dlg = root.querySelector(".catalog-dialog");
    if (!dlg || typeof dlg.showModal !== "function") return;
    var cat = dlg.querySelector(".catalog-dialog__cat"), title = dlg.querySelector("h2"),
      desc = dlg.querySelector(".catalog-dialog__desc"), specs = dlg.querySelector(".catalog-specs"),
      note = dlg.querySelector(".catalog-dialog__note"), closeBtn = dlg.querySelector(".catalog-dialog__close"),
      cta = dlg.querySelector(".catalog-dialog__cta");

    root.addEventListener("click", function (e) {
      var btn = e.target.closest(".catalog-item");
      if (!btn) return;
      var group = btn.closest(".catalog-group");
      cat.textContent = btn.getAttribute("data-cat") || (group && group.querySelector("h3") ? group.querySelector("h3").textContent : "");
      title.textContent = btn.getAttribute("data-name") || btn.firstElementChild.textContent;
      desc.textContent = btn.getAttribute("data-desc") || "";
      var rawSpecs = btn.getAttribute("data-specs");
      if (rawSpecs) {
        specs.hidden = false;
        specs.replaceChildren();
        rawSpecs.split("|").forEach(function (pair) {
          var idx = pair.indexOf(":");
          if (idx < 0) return;
          var row = doc.createElement("div"); row.className = "catalog-spec";
          var dt = doc.createElement("dt"); dt.textContent = pair.slice(0, idx).trim();
          var dd = doc.createElement("dd"); dd.textContent = pair.slice(idx + 1).trim();
          row.append(dt, dd); specs.appendChild(row);
        });
      } else {
        specs.hidden = true;
      }
      var n = btn.getAttribute("data-note") || "";
      note.textContent = n; note.hidden = !n;
      dlg.showModal();
      dlg.scrollTop = 0;
    });
    if (closeBtn) closeBtn.addEventListener("click", function () { dlg.close(); });
    if (cta) cta.addEventListener("click", function () { dlg.close(); });
    dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
  });

  /* Contact forms — Web3Forms with mailto fallback */
  doc.querySelectorAll("form[data-form]").forEach(function (form) {
    var status = form.querySelector(".form__status");
    function setStatus(msg, cls) { if (status) { status.textContent = msg; status.className = "form__status " + (cls || ""); } }
    function validate() {
      var ok = true;
      form.querySelectorAll("[required]").forEach(function (f) {
        var wrap = f.closest(".field, .check");
        var valid = f.type === "checkbox" ? f.checked : f.value.trim() !== "" && (f.type !== "email" || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.value));
        if (wrap) wrap.classList.toggle("is-invalid", !valid);
        if (!valid) ok = false;
      });
      return ok;
    }
    form.addEventListener("input", function (e) {
      var wrap = e.target.closest(".is-invalid"); if (wrap) wrap.classList.remove("is-invalid");
    });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!validate()) { setStatus("Please complete the required fields.", "is-err"); return; }
      var data = new FormData(form);
      if (data.get("botcheck")) return;
      var key = data.get("access_key") || "";
      if (!key || key.indexOf("YOUR_") === 0) {           // not configured yet -> open email client
        var lines = ["Name: " + data.get("name"), "Company: " + data.get("company"), "Email: " + data.get("email"),
          "Phone: " + (data.get("phone") || "-"), "Interest: " + (data.get("interest") || "-"), "", data.get("message")];
        window.location.href = "mailto:Nhu.pham@vacif.com?subject=" + encodeURIComponent("Consultation request – " + data.get("company")) +
          "&body=" + encodeURIComponent(lines.join("\n"));
        setStatus("Opening your email client…", "is-ok");
        return;
      }
      var btn = form.querySelector("[type=submit]"); btn.disabled = true;
      setStatus("Sending…");
      fetch(form.action, { method: "POST", headers: { Accept: "application/json" }, body: data })
        .then(function (r) { return r.json(); })
        .then(function (res) {
          if (res.success) { form.reset(); setStatus("Thank you! Our team will contact you within one business day.", "is-ok"); }
          else throw new Error(res.message);
        })
        .catch(function () { setStatus("Sorry, something went wrong. Please email Nhu.pham@vacif.com or call +84 28 7303 5399.", "is-err"); })
        .then(function () { btn.disabled = false; });
    });
  });
})();
