/* IdeaWider — 공통 스크립트 (테마, 메뉴, 검색, 공유, 문의 폼) */
(function () {
  "use strict";

  /* ---------- 다크 모드 ---------- */
  var root = document.documentElement;
  var toggle = document.querySelector(".theme-toggle");
  function currentTheme() {
    if (root.dataset.theme) return root.dataset.theme;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function syncToggle() {
    if (!toggle) return;
    var dark = currentTheme() === "dark";
    toggle.setAttribute("aria-pressed", dark ? "true" : "false");
    toggle.setAttribute("aria-label", dark ? "라이트 모드로 전환" : "다크 모드로 전환");
  }
  if (toggle) {
    syncToggle();
    toggle.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try { localStorage.setItem("mp-theme", next); } catch (e) {}
      syncToggle();
    });
  }

  /* ---------- 모바일 메뉴 ---------- */
  var menuBtn = document.querySelector(".menu-toggle");
  var mobileNav = document.getElementById("mobile-nav");
  if (menuBtn && mobileNav) {
    menuBtn.addEventListener("click", function () {
      var open = mobileNav.hasAttribute("hidden");
      if (open) mobileNav.removeAttribute("hidden");
      else mobileNav.setAttribute("hidden", "");
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  /* ---------- 홈 제목 검색 ---------- */
  var input = document.querySelector("[data-filter-input]");
  var list = document.querySelector("[data-filter-list]");
  var emptyMsg = document.querySelector("[data-empty]");
  if (input && list) {
    input.addEventListener("input", function () {
      var q = input.value.trim().toLowerCase();
      var cards = list.querySelectorAll(".card");
      var shown = 0;
      cards.forEach(function (card) {
        var hay = (card.dataset.title || "").toLowerCase();
        var hit = !q || hay.indexOf(q) !== -1;
        card.style.display = hit ? "" : "none";
        if (hit) shown++;
      });
      if (emptyMsg) emptyMsg.hidden = shown !== 0;
    });
  }

  /* ---------- 공유 ---------- */
  document.querySelectorAll("[data-share]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var url = window.location.href;
      var title = document.title;
      if (btn.dataset.share === "native" && navigator.share) {
        navigator.share({ title: title, url: url }).catch(function () {});
        return;
      }
      if (btn.dataset.share === "copy") {
        var done = function () { flash(btn, "복사했어요"); };
        if (navigator.clipboard) {
          navigator.clipboard.writeText(url).then(done, function () { window.prompt("아래 주소를 복사하세요", url); });
        } else {
          window.prompt("아래 주소를 복사하세요", url);
        }
        return;
      }
      if (btn.dataset.share === "native") {
        var ok = function () { flash(btn, "복사했어요"); };
        if (navigator.clipboard) navigator.clipboard.writeText(url).then(ok);
      }
    });
  });

  function flash(btn, text) {
    var original = btn.textContent;
    btn.textContent = text;
    setTimeout(function () { btn.textContent = original; }, 1400);
  }

  /* ---------- 문의 폼: 메일 앱으로 넘기기 ---------- */
  var form = document.querySelector("[data-contact-form]");
  if (form) {
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var kind = (form.elements.kind || {}).value || "문의";
      var email = (form.elements.email || {}).value || "";
      var message = (form.elements.message || {}).value || "";
      var subject = "[IdeaWider] " + kind + (email ? " — " + email : "");
      var body = message + "\n\n---\n회신 받을 이메일: " + email + "\n보낸 페이지: " + window.location.href;
      window.location.href =
        "mailto:ideawider@gmail.com?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
    });
  }

  /* ---------- 푸터 연도 ---------- */
  var yearEl = document.querySelector("[data-year]");
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());
})();
