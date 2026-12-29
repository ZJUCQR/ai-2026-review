(function () {
  const root = document.documentElement;
  const toggleBtn = document.getElementById("theme-toggle");
  const progressBar = document.getElementById("progress-bar");
  const topbar = document.getElementById("site-header");
  const hero = document.getElementById("hero-cover");

  // 1. Theme initialization and persistence (default Obsidian & Glacier Dark)
  const saved = localStorage.getItem("theme");
  const initialTheme = saved === "light" || saved === "dark" ? saved : "dark";
  applyTheme(initialTheme);

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("theme", theme);
    } catch (e) {}
    if (toggleBtn) {
      toggleBtn.setAttribute("aria-label", theme === "dark" ? "Switch to light mode" : "Switch to dark mode");
      toggleBtn.innerHTML =
        theme === "dark"
          ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M4.93 4.93l1.56 1.56M17.51 17.51l1.56 1.56M2.5 12h2.2M19.3 12h2.2M4.93 19.07l1.56-1.56M17.51 6.49l1.56-1.56"/></svg>'
          : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.2 14.2A8.5 8.5 0 0 1 9.8 3.8a8.5 8.5 0 1 0 10.4 10.4z"/></svg>';
    }
  }

  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
    });
  }

  // 2. Reading progress bar + docked header state after cover
  function onScrollFrame() {
    if (progressBar) {
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      const pct = docHeight > 0 ? Math.min(100, Math.max(0, (window.scrollY / docHeight) * 100)) : 0;
      progressBar.style.width = pct.toFixed(1) + "%";
    }
    if (topbar && hero) {
      const docked = hero.getBoundingClientRect().bottom < 120;
      topbar.classList.toggle("is-docked", docked);
    }
  }
  window.addEventListener("scroll", onScrollFrame, { passive: true });
  onScrollFrame();

  // 3. Left sticky ToC scrollspy
  const tocLinks = Array.from(document.querySelectorAll(".toc-sidebar a"));
  const allHeadings = tocLinks
    .map(function (a) {
      const id = decodeURIComponent(a.getAttribute("href").slice(1));
      return document.getElementById(id);
    })
    .filter(Boolean);

  function onScrollSpy() {
    let current = null;
    for (let i = 0; i < allHeadings.length; i++) {
      if (allHeadings[i].getBoundingClientRect().top <= 130) current = allHeadings[i];
    }
    tocLinks.forEach(function (a) {
      const id = decodeURIComponent(a.getAttribute("href").slice(1));
      a.classList.toggle("active", Boolean(current && current.id === id));
    });
  }
  window.addEventListener("scroll", onScrollSpy, { passive: true });
  onScrollSpy();

  // 4. Interactive Closed-Loop Radar Hexagon (vertex + spoke + circuit trace sync)
  const hexEl = document.getElementById("hex-showcase");
  if (hexEl) {
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
    const hexSvg = hexEl.querySelector(".hex-lines");
    if (hexSvg && reduced && reduced.matches && typeof hexSvg.pauseAnimations === "function") {
      hexSvg.pauseAnimations();
    }

    const pillarCards = Array.from(hexEl.querySelectorAll(".hex-card"));
    const hexVertices = Array.from(hexEl.querySelectorAll(".hex-vertex"));
    const hexSpokes = Array.from(hexEl.querySelectorAll(".hex-spoke"));
    const hexTraces = Array.from(hexEl.querySelectorAll(".hex-trace"));

    function setActivePillar(idx) {
      const match = function (el) {
        return idx !== null && el.getAttribute("data-idx") === String(idx);
      };
      pillarCards.forEach(function (el) { el.classList.toggle("is-highlighted", match(el)); });
      hexVertices.forEach(function (el) { el.classList.toggle("is-highlighted", match(el)); });
      hexSpokes.forEach(function (el) { el.classList.toggle("is-highlighted", match(el)); });
      hexTraces.forEach(function (el) { el.classList.toggle("is-highlighted", match(el)); });
    }

    pillarCards.forEach(function (card) {
      const idx = card.getAttribute("data-idx");
      card.addEventListener("mouseenter", function () { setActivePillar(idx); });
      card.addEventListener("mouseleave", function () { setActivePillar(null); });
      card.addEventListener("focus", function () { setActivePillar(idx); });
      card.addEventListener("blur", function () { setActivePillar(null); });
    });

    hexVertices.forEach(function (v) {
      const idx = v.getAttribute("data-idx");
      const href = v.getAttribute("data-href");
      v.addEventListener("mouseenter", function () { setActivePillar(idx); });
      v.addEventListener("mouseleave", function () { setActivePillar(null); });
      v.addEventListener("click", function () {
        if (href && href.startsWith("#")) {
          const el = document.getElementById(href.slice(1));
          if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });
  }

  // 5. Gentle scroll-reveal choreography
  if ("IntersectionObserver" in window && !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches)) {
    const revealTargets = Array.from(document.querySelectorAll(".post-content figure, .post-content .table-wrap"));
    const io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-revealed");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -32px 0px" }
    );
    revealTargets.forEach(function (el) {
      const rect = el.getBoundingClientRect();
      if (rect.top < window.innerHeight) {
        el.classList.add("is-revealed");
      } else {
        el.classList.add("will-reveal");
        io.observe(el);
      }
    });
  }
})();
