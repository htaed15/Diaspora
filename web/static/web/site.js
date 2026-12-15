// Шапка сайта: каталог разделов (и фильтр разделов на карте), выбор места, закрытие выпадающих панелей.
(function () {
  // Компьютер с мышью: разделы надраздела показываются справа при наведении, клик открывает страницу надраздела.
  // Телефон и планшет: нажатие на надраздел раскрывает его разделы.
  var desktop = window.matchMedia("(hover: hover) and (min-width: 761px)");

  document.querySelectorAll("[data-cat]").forEach(function (root) {
    var sections = root.querySelectorAll("[data-cat-item]");

    function show(li) {
      sections.forEach(function (other) { other.classList.toggle("is-open", other === li); });
    }

    root.addEventListener("toggle", function () {
      if (root.open && desktop.matches && sections.length && !root.querySelector("[data-cat-item].is-open")) {
        show(sections[0]);
      }
    });

    sections.forEach(function (li) {
      var link = li.querySelector("[data-cat-link]");
      li.addEventListener("mouseenter", function () { if (desktop.matches) { show(li); } });
      link.addEventListener("focus", function () { if (desktop.matches) { show(li); } });
      link.addEventListener("click", function (e) {
        if (desktop.matches || !li.hasAttribute("data-has-subs")) { return; }
        e.preventDefault();
        if (li.classList.contains("is-open")) { li.classList.remove("is-open"); } else { show(li); }
      });
    });
  });

  // Выбор места: поиск города по названию на любом языке, Enter открывает первый найденный.
  document.querySelectorAll("[data-loc]").forEach(function (root) {
    var search = root.querySelector("[data-loc-search]");
    var items = root.querySelectorAll("[data-loc-list] li[data-search]");
    var empty = root.querySelector("[data-loc-empty]");
    // на телефоне не ставим курсор в поиск сразу, иначе клавиатура закроет список
    root.addEventListener("toggle", function () { if (root.open && desktop.matches) { search.focus(); } });
    search.addEventListener("input", function () {
      var q = search.value.trim().toLowerCase();
      var shown = 0;
      items.forEach(function (li) {
        // без запроса — только города с объявлениями; пустые (data-empty) находит поиск
        var ok = q ? li.getAttribute("data-search").indexOf(q) !== -1 : !li.hasAttribute("data-empty");
        li.hidden = !ok;
        if (ok) { shown += 1; }
      });
      empty.hidden = shown > 0;
    });
    search.addEventListener("keydown", function (e) {
      if (e.key !== "Enter") { return; }
      e.preventDefault();
      var first = Array.prototype.find.call(items, function (li) { return !li.hidden; });
      if (first) { window.location.href = first.querySelector("a").href; }
    });
  });

  // Ряд партнёров на главной: стрелки листают на ширину видимой части; если всё помещается — стрелок нет.
  document.querySelectorAll("[data-row]").forEach(function (row) {
    var arrows = row.parentNode.querySelector("[data-row-arrows]");
    if (!arrows) { return; }
    var prev = arrows.querySelector("[data-row-prev]");
    var next = arrows.querySelector("[data-row-next]");
    function update() {
      var max = row.scrollWidth - row.clientWidth;
      arrows.hidden = max <= 4;
      prev.disabled = row.scrollLeft <= 4;
      next.disabled = row.scrollLeft >= max - 4;
    }
    prev.addEventListener("click", function () { row.scrollBy({ left: -row.clientWidth * 0.9, behavior: "smooth" }); });
    next.addEventListener("click", function () { row.scrollBy({ left: row.clientWidth * 0.9, behavior: "smooth" }); });
    row.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  });

  // Фото и видео заведения: открываются поверх страницы, а не в новой вкладке, и листаются вместе.
  // Листание — стрелками на экране и клавиатуре или свайпом; закрытие — крестик, клик мимо, Esc.
  var media = Array.prototype.slice.call(document.querySelectorAll("a[data-lightbox]"));
  if (media.length) {
    var box = document.createElement("div");
    box.className = "lightbox";
    box.hidden = true;
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.innerHTML =
      '<button class="lightbox__btn lightbox__close" type="button" aria-label="Close">×</button>' +
      '<button class="lightbox__btn lightbox__prev" type="button" aria-label="Previous">‹</button>' +
      '<div class="lightbox__stage"></div>' +
      '<button class="lightbox__btn lightbox__next" type="button" aria-label="Next">›</button>' +
      '<span class="lightbox__count"></span>';
    document.body.appendChild(box);
    var stage = box.querySelector(".lightbox__stage");
    var counter = box.querySelector(".lightbox__count");
    var current = 0;
    var touchX = null;

    function show(index) {
      current = (index + media.length) % media.length;
      var link = media[current];
      var item;
      if (link.hasAttribute("data-video")) {
        item = document.createElement("video");
        item.controls = true;
        item.autoplay = true;
        item.playsInline = true;
      } else {
        item = document.createElement("img");
        item.alt = (link.querySelector("img") || {}).alt || "";
      }
      item.className = "lightbox__item";
      item.src = link.href;
      stage.textContent = "";  // прежнее видео останавливается и убирается
      stage.appendChild(item);
      counter.textContent = media.length > 1 ? (current + 1) + " / " + media.length : "";
    }
    function openBox(index) {
      box.hidden = false;
      document.documentElement.classList.add("no-scroll");
      show(index);
      box.querySelector(".lightbox__close").focus();
    }
    function closeBox() {
      box.hidden = true;
      stage.textContent = "";
      document.documentElement.classList.remove("no-scroll");
      media[current].focus();
    }

    if (media.length < 2) {
      box.querySelector(".lightbox__prev").hidden = true;
      box.querySelector(".lightbox__next").hidden = true;
    }
    media.forEach(function (link, index) {
      link.addEventListener("click", function (e) {
        if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) { return; }  // «открыть в новой вкладке» остаётся
        e.preventDefault();
        openBox(index);
      });
    });
    box.addEventListener("click", function (e) {
      if (e.target.closest(".lightbox__prev")) { show(current - 1); }
      else if (e.target.closest(".lightbox__next")) { show(current + 1); }
      else if (!e.target.closest(".lightbox__item")) { closeBox(); }
    });
    document.addEventListener("keydown", function (e) {
      if (box.hidden) { return; }
      if (e.key === "Escape") { closeBox(); }
      else if (e.key === "ArrowLeft" && media.length > 1) { e.preventDefault(); show(current - 1); }
      else if (e.key === "ArrowRight" && media.length > 1) { e.preventDefault(); show(current + 1); }
    });
    box.addEventListener("touchstart", function (e) { touchX = e.touches[0].clientX; }, { passive: true });
    box.addEventListener("touchend", function (e) {
      if (touchX === null || media.length < 2) { return; }
      var dx = e.changedTouches[0].clientX - touchX;
      touchX = null;
      if (Math.abs(dx) > 50) { show(current + (dx < 0 ? 1 : -1)); }
    });
  }

  // Клик мимо панели или Esc закрывает её; открытой бывает только одна панель.
  function closeAll(except) {
    document.querySelectorAll("details[data-cat][open], details[data-loc][open]").forEach(function (d) {
      if (d !== except) { d.open = false; }
    });
  }
  document.addEventListener("click", function (e) {
    var inside = e.target.closest ? e.target.closest("details[data-cat], details[data-loc]") : null;
    closeAll(inside);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { closeAll(null); }
  });
})();

// Страница объявления: посетитель нажал на контакт (телефон, Telegram, Instagram, сайт, маршрут).
// Это считается в статистике владельца («открыли контакты»); вошедшего через неделю бот спросит, как всё прошло.
// В одной вкладке каждое объявление считается один раз.
(function () {
  var side = document.querySelector("[data-contact-ping]");
  if (!side) { return; }
  var url = side.getAttribute("data-contact-ping");
  var sent = false;
  try { sent = window.sessionStorage.getItem("ping:" + url) === "1"; } catch (error) { /* хранилище недоступно */ }
  side.addEventListener("click", function (e) {
    var link = e.target.closest ? e.target.closest("a") : null;
    if (sent || !link || link.hasAttribute("data-no-ping")) { return; }
    sent = true;
    try { window.sessionStorage.setItem("ping:" + url, "1"); } catch (error) { /* не страшно */ }
    try {
      fetch(url, {
        method: "POST",
        credentials: "same-origin",
        keepalive: true,
        headers: {"X-CSRFToken": side.getAttribute("data-csrf")}
      }).catch(function () {});
    } catch (error) { /* старый браузер без fetch: просто не запоминаем */ }
  });
})();

// «Поделиться» на странице объявления и в кабинете: на телефоне — системное меню (Telegram, WhatsApp, Viber…),
// на компьютере ссылка копируется в буфер обмена. Кнопка в разметке скрыта и появляется только здесь.
(function () {
  document.querySelectorAll("[data-share]").forEach(function (button) {
    var label = button.textContent;
    var timer = null;
    var url = new URL(button.getAttribute("data-share-url") || window.location.pathname, window.location.href).href;
    var text = button.getAttribute("data-share-text") || document.title;
    button.hidden = false;
    function copied() {
      button.textContent = button.getAttribute("data-share-done") || label;
      window.clearTimeout(timer);
      timer = window.setTimeout(function () { button.textContent = label; }, 2500);
    }
    function copy() {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(copied, function () { window.prompt(label, url); });
      } else {
        window.prompt(label, url);
      }
    }
    button.addEventListener("click", function () {
      if (!navigator.share) { copy(); return; }
      // отказ посетителя (закрыл меню) — не ошибка; если меню не открылось вовсе, копируем ссылку
      navigator.share({ title: text, text: text, url: url }).catch(function (error) {
        if (!error || error.name !== "AbortError") { copy(); }
      });
    });
  });
})();

// Тема оформления. Сама по себе — как в системе (в Mini App — как в Telegram). Выбор в кабинете
// запоминает браузер; до отрисовки его применяет однострочный скрипт в <head> (base.html).
(function () {
  var root = document.documentElement;

  function read(storage) {
    try {
      var value = window[storage].getItem("theme");
      return value === "dark" || value === "light" ? value : null;
    } catch (error) {
      return null;
    }
  }

  // Панель браузера на телефоне красится под шапку. Пока тема «как в системе», работают оба цвета,
  // светлый и тёмный; при выбранной теме оба получают её цвет.
  function paintBrowserBar() {
    var forced = root.getAttribute("data-theme");
    var metas = document.querySelectorAll('meta[name="theme-color"]');
    var colours = {};
    metas.forEach(function (meta) {
      if (!meta.hasAttribute("data-own")) { meta.setAttribute("data-own", meta.getAttribute("content")); }
      var dark = (meta.getAttribute("media") || "").indexOf("dark") !== -1;
      colours[dark ? "dark" : "light"] = meta.getAttribute("data-own");
    });
    metas.forEach(function (meta) { meta.setAttribute("content", colours[forced] || meta.getAttribute("data-own")); });
  }

  function choose(choice) {
    try {
      if (choice === "auto") { window.localStorage.removeItem("theme"); } else { window.localStorage.setItem("theme", choice); }
    } catch (error) { /* без хранилища выбор продержится до ухода со страницы */ }
    var theme = choice === "auto" ? read("sessionStorage") : choice;
    if (theme) { root.setAttribute("data-theme", theme); } else { root.removeAttribute("data-theme"); }
    paintBrowserBar();
  }

  paintBrowserBar();

  document.querySelectorAll("[data-theme-switch]").forEach(function (box) {
    var buttons = box.querySelectorAll("[data-theme-choice]");

    function mark(current) {
      buttons.forEach(function (button) {
        button.setAttribute("aria-pressed", button.getAttribute("data-theme-choice") === current ? "true" : "false");
      });
    }

    mark(read("localStorage") || "auto");
    buttons.forEach(function (button) {
      button.addEventListener("click", function () {
        var choice = button.getAttribute("data-theme-choice");
        choose(choice);
        mark(choice);
      });
    });
    box.hidden = false;
  });
})();
