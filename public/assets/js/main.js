/* Cultural Memory — small progressive enhancements. The site works without JS. */
(function () {
  "use strict";
  var doc = document.documentElement;
  doc.classList.add("js");

  /* ---- header: solid once scrolled ---- */
  var header = document.querySelector("[data-header]");
  function onScroll() {
    if (header) header.classList.toggle("is-scrolled", window.scrollY > 24);
  }
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* ---- mobile navigation ---- */
  var toggle = document.querySelector("[data-nav-toggle]");
  if (toggle && header) {
    function setOpen(open) {
      header.classList.toggle("is-open", open);
      document.body.classList.toggle("nav-open", open);
      toggle.setAttribute("aria-expanded", String(open));
    }
    toggle.addEventListener("click", function () {
      setOpen(!header.classList.contains("is-open"));
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") setOpen(false);
    });
    window.addEventListener("resize", function () {
      if (window.innerWidth > 1200) setOpen(false);
    });
  }

  /* ---- reveal on scroll ---- */
  var reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
    reveals.forEach(function (el, i) {
      el.style.transitionDelay = (i % 3) * 80 + "ms";
      io.observe(el);
    });
  } else {
    reveals.forEach(function (el) { el.classList.add("is-visible"); });
  }

  /* ---- team bios (native <dialog>) ---- */
  document.querySelectorAll("[data-dialog]").forEach(function (btn) {
    var dlg = document.getElementById(btn.getAttribute("data-dialog"));
    if (!dlg || typeof dlg.showModal !== "function") return;
    btn.addEventListener("click", function () { dlg.showModal(); });
    dlg.addEventListener("click", function (e) {
      if (e.target === dlg || e.target.hasAttribute("data-dialog-close")) dlg.close();
    });
  });

  /* ---- lightbox for galleries ---- */
  var links = Array.prototype.slice.call(document.querySelectorAll("a[data-lightbox]"));
  if (links.length) {
    var box = document.createElement("dialog");
    box.className = "lightbox";
    box.setAttribute("aria-label", "Image viewer");
    box.innerHTML =
      '<img alt="">' +
      '<button class="lightbox__close" type="button" aria-label="Close">×</button>' +
      '<button class="lightbox__prev" type="button" aria-label="Previous">‹</button>' +
      '<button class="lightbox__next" type="button" aria-label="Next">›</button>' +
      '<span class="lightbox__count"></span>';
    document.body.appendChild(box);
    var img = box.querySelector("img");
    var count = box.querySelector(".lightbox__count");
    var group = [], index = 0;

    function show(i) {
      index = (i + group.length) % group.length;
      var a = group[index];
      var thumb = a.querySelector("img");
      img.src = a.getAttribute("href");
      img.alt = thumb ? thumb.alt : "";
      count.textContent = (index + 1) + " / " + group.length;
    }
    links.forEach(function (a) {
      a.addEventListener("click", function (e) {
        if (typeof box.showModal !== "function") return;
        e.preventDefault();
        var parent = a.closest(".cm-gallery, .masonry, .prose") || document.body;
        group = links.filter(function (l) { return parent.contains(l); });
        show(group.indexOf(a));
        box.showModal();
      });
    });
    box.querySelector(".lightbox__close").addEventListener("click", function () { box.close(); });
    box.querySelector(".lightbox__prev").addEventListener("click", function () { show(index - 1); });
    box.querySelector(".lightbox__next").addEventListener("click", function () { show(index + 1); });
    box.addEventListener("click", function (e) { if (e.target === box) box.close(); });
    box.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") show(index - 1);
      if (e.key === "ArrowRight") show(index + 1);
    });
    var startX = null;
    box.addEventListener("touchstart", function (e) { startX = e.touches[0].clientX; }, { passive: true });
    box.addEventListener("touchend", function (e) {
      if (startX === null) return;
      var dx = e.changedTouches[0].clientX - startX;
      if (Math.abs(dx) > 50) show(index + (dx < 0 ? 1 : -1));
      startX = null;
    });
  }

  /* ---- copy IBAN / account number ---- */
  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.getAttribute("data-copy");
      var label = btn.textContent;
      var done = function () {
        btn.textContent = btn.getAttribute("data-copied");
        btn.classList.add("is-done");
        setTimeout(function () { btn.textContent = label; btn.classList.remove("is-done"); }, 1800);
      };
      if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, function () {});
    });
  });

  /* ---- contact form ---- */
  var form = document.querySelector("[data-contact-form]");
  if (form) {
    var status = form.querySelector(".form__status");
    var submit = form.querySelector("[type=submit]");
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (form._gotcha && form._gotcha.value) return; // spam trap
      var d = form.dataset;
      var data = new FormData(form);
      status.classList.remove("is-error");

      if (!d.endpoint) {
        // No form service configured: open the visitor's email app instead.
        var body = data.get("message") + "\n\n— " + data.get("name") + "\n" + data.get("email") +
          (data.get("phone") ? "\n" + data.get("phone") : "");
        window.location.href = "mailto:" + d.email +
          "?subject=" + encodeURIComponent("Website message from " + data.get("name")) +
          "&body=" + encodeURIComponent(body);
        status.textContent = d.msgMailto;
        return;
      }

      submit.disabled = true;
      status.textContent = d.msgSending;
      fetch(d.endpoint, { method: "POST", body: data, headers: { Accept: "application/json" } })
        .then(function (r) {
          if (!r.ok) throw new Error(r.status);
          form.reset();
          status.textContent = d.msgOk;
        })
        .catch(function () {
          status.classList.add("is-error");
          status.textContent = d.msgErr + " " + d.email;
        })
        .then(function () { submit.disabled = false; });
    });
  }
})();
