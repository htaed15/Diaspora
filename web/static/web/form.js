// Анкета заведения: страна и её города, название для «Другого города», подтверждение места на карте.
(function () {
  var form = document.querySelector("[data-biz-form]");
  if (!form) { return; }

  var city = form.querySelector("[name=city]");
  var cityName = form.querySelector("[name=city_name]");
  var cityNameBox = form.querySelector("[data-city-name]");
  var address = form.querySelector("[name=address]");
  var others = (form.getAttribute("data-other-cities") || "").split(",");

  function isOther() { return others.indexOf(city.value) !== -1; }

  // --- страна: список городов зависит от неё ---
  var countryBox = form.querySelector("[data-country-box]");
  var country = form.querySelector("[data-country]");
  var countryList = [];
  try { countryList = JSON.parse(document.getElementById("form-countries").textContent); } catch (e) { countryList = []; }

  function countryEntry(code) {
    for (var i = 0; i < countryList.length; i++) { if (countryList[i].code === code) { return countryList[i]; } }
    return null;
  }
  function countryOfCity(id) {
    for (var i = 0; i < countryList.length; i++) {
      for (var j = 0; j < countryList[i].cities.length; j++) {
        if (String(countryList[i].cities[j][0]) === String(id)) { return countryList[i]; }
      }
    }
    return null;
  }
  // страна выбранного города; пока город не выбран — страна из списка стран
  function currentCountry() { return countryOfCity(city.value) || (country ? countryEntry(country.value) : null); }

  // В списке городов остаются города одной страны. keep — город, который должен остаться выбранным;
  // без него первой строкой стоит «Выберите город».
  function fillCities(entry, keep) {
    while (city.firstChild) { city.removeChild(city.firstChild); }
    var kept = false;
    entry.cities.forEach(function (row) { if (String(row[0]) === String(keep)) { kept = true; } });
    if (!kept) {
      var pick = document.createElement("option");
      pick.value = "";
      pick.textContent = country.getAttribute("data-pick") || "";
      city.appendChild(pick);
    }
    entry.cities.forEach(function (row) {
      var option = document.createElement("option");
      option.value = String(row[0]);
      option.textContent = row[1];
      city.appendChild(option);
    });
    city.value = kept ? String(keep) : "";
  }

  if (country && countryBox && countryList.length > 1) {
    var start = countryEntry(country.getAttribute("data-start")) || countryOfCity(city.value) || countryList[0];
    var selectedCountry = countryOfCity(city.value);
    country.value = start.code;
    fillCities(start, selectedCountry && selectedCountry.code === start.code ? city.value : "");
    countryBox.hidden = false;
    country.addEventListener("change", function () {
      var entry = countryEntry(country.value);
      if (!entry) { return; }
      fillCities(entry, "");
      // в новой стране — её валюта (вакансия, жильё)
      var currency = form.querySelector("[name=salary_currency], [name=price_currency]");
      if (currency && entry.currency) { currency.value = entry.currency; }
      city.dispatchEvent(new Event("change"));
    });
  }

  // --- название города ---
  function toggleCityName() {
    cityNameBox.hidden = !isOther();
    if (!isOther()) { cityName.value = ""; }
  }
  city.addEventListener("change", function () {
    toggleCityName();
    if (isOther()) { cityName.focus(); }
  });
  toggleCityName();

  // --- место на карте ---
  var box = form.querySelector("[data-locate]");
  var lat = form.querySelector("[name=latitude]");
  var lng = form.querySelector("[name=longitude]");
  var ok = form.querySelector("[name=location_ok]");
  var confirmBox = box.querySelector("[data-locate-confirm]");
  var status = box.querySelector("[data-locate-status]");
  var mapBox = box.querySelector("[data-locate-map]");
  var findButton = box.querySelector("[data-locate-find]");
  var map = null;
  var marker = null;
  var busy = false;
  var auto = form.querySelector("[name=location_auto]");
  // Библиотека карты подключена обычным тегом перед этим файлом: если её нет сейчас, она не загрузилась совсем
  var mapLibrary = typeof L !== "undefined";
  if (!mapLibrary && auto) { auto.value = "1"; }

  // Карта не загрузилась (сервис карт недоступен с этого телефона): не держим человека — адрес примем без
  // метки, точку по адресу найдёт сервер.
  function noMap() {
    if (auto) { auto.value = "1"; }
    mapBox.hidden = true;
    confirmBox.hidden = true;
    status.textContent = message("no-map");
  }

  function message(name) { return box.getAttribute("data-msg-" + name) || ""; }

  function setPoint(point) {
    lat.value = point.lat.toFixed(6);
    lng.value = point.lng.toFixed(6);
    confirmBox.hidden = false;
  }

  function placeMarker(point) {
    if (!marker) {
      marker = L.marker(point, { draggable: true }).addTo(map);
      marker.on("dragend", function () { setPoint(marker.getLatLng()); ok.checked = false; checkPin(); });
    } else {
      marker.setLatLng(point);
    }
    setPoint(L.latLng(point));
  }

  function showMap(center, zoom) {
    mapBox.hidden = false;
    if (!map) {
      if (typeof L === "undefined") { return false; }  // карта не загрузилась (нет сети)
      map = L.map(mapBox, { scrollWheelZoom: false }).setView(center, zoom);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        // сервер карт отдаёт плитки только с заголовком Referer (адресом страницы)
        maxZoom: 19, attribution: "&copy; OpenStreetMap", referrerPolicy: "strict-origin-when-cross-origin",
      }).addTo(map);
      map.on("click", function (e) { placeMarker(e.latlng); ok.checked = false; checkPin(); });
    } else {
      map.setView(center, zoom);
    }
    map.invalidateSize();
    return true;
  }

  // Метку можно поставить только внутри страны объявления. Страну точки называет сервер (он спрашивает
  // сервис карт); метка за границей убирается, карта остаётся — автор ставит её заново. Когда автор сохраняет
  // анкету, сервер проверяет метку ещё раз. Точку, найденную поиском по адресу, не проверяем: поиск и так
  // идёт только по выбранной стране.
  var pinCheck = 0;
  function checkPin() {
    if (!lat.value || !city.value) { return; }
    var mine = ++pinCheck;
    var query = "?city=" + encodeURIComponent(city.value) + "&lat=" + lat.value + "&lng=" + lng.value;
    fetch("/my/geocode/pin/" + query, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (response) {
        if (response.status === 429) {  // сервис карт отвечает не чаще раза в секунду — спросим чуть позже
          return wait(1200).then(function () { if (mine === pinCheck) { checkPin(); } return null; });
        }
        return response.ok ? response.json() : null;
      })
      .then(function (data) {
        if (!data || mine !== pinCheck || data.ok !== false) { return; }
        reset(message("outside").split("{country}").join(data.country || ""));
      })
      .catch(function () { /* нет связи — метку проверит сервер при сохранении */ });
  }

  function reset(text) {
    if (auto && mapLibrary) { auto.value = ""; }
    lat.value = "";
    lng.value = "";
    ok.checked = false;
    confirmBox.hidden = true;
    if (marker) { map.removeLayer(marker); marker = null; }
    status.textContent = text || "";
  }

  // Адрес ищет сам браузер в сервисе карт OpenStreetMap (не чаще запроса в секунду): сначала город,
  // потом дом, дом без дроби и улицу. Если сервис из браузера недоступен — то же самое делает наш сервер.
  var GEOCODER = "https://nominatim.openstreetmap.org/search?format=json&limit=1";
  var countries = {};
  try { countries = JSON.parse(document.getElementById("city-countries").textContent); } catch (e) { countries = {}; }

  function variants(text) {
    // «Fáskerti út 195/61» → он сам, «Fáskerti út 195», «Fáskerti út»
    var list = [{ text: text, kind: "house" }];
    var simpler = text.replace(/(\d+)\s*[\/\\-]\s*[\w.]+\s*$/, "$1");
    if (simpler !== text) { list.push({ text: simpler, kind: "house" }); }
    var street = simpler.replace(/[\s,]+\d[\w.\/\\-]*\.?\s*$/, "").replace(/^[\s,]+|[\s,]+$/g, "");
    if (street && street !== simpler && !/^\d+$/.test(street)) { list.push({ text: street, kind: "street" }); }
    return list;
  }

  function wait(ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); }

  function lookup(query, code) {
    var url = GEOCODER + "&q=" + encodeURIComponent(query) + (code ? "&countrycodes=" + code : "");
    return fetch(url, { headers: { Accept: "application/json" } })
      .then(function (response) {
        if (!response.ok) { throw new Error("geocoder " + response.status); }
        return response.json();
      })
      .then(function (rows) { return rows.length ? [parseFloat(rows[0].lat), parseFloat(rows[0].lon)] : null; });
  }

  function findInBrowser() {
    var selected = city.options[city.selectedIndex];
    var town = isOther() ? cityName.value.trim() : (selected ? selected.text.trim() : "");
    var code = countries[city.value] || "";
    var result = { found: "", lat: null, lng: null, zoom: 13 };
    // первый запрос — город; если не удался он, считаем, что сервис из браузера недоступен
    var chain = lookup(town, code).then(function (center) {
      if (center) { result.found = "city"; result.lat = center[0]; result.lng = center[1]; }
    });
    variants(address.value.trim()).forEach(function (variant) {
      chain = chain.then(function () {
        if (result.found === "house" || result.found === "street") { return null; }
        return wait(1100).then(function () {
          return lookup(variant.text + ", " + town, code).then(function (point) {
            if (!point) { return; }
            result.found = variant.kind;
            result.lat = point[0];
            result.lng = point[1];
            result.zoom = variant.kind === "house" ? 17 : 16;
          }, function () { /* сервис перестал отвечать — остаётся то, что уже нашли */ });
        });
      });
    });
    return chain.then(function () { return result; });
  }

  function findOnServer() {
    var query = "?city=" + encodeURIComponent(city.value) + "&city_name=" + encodeURIComponent(cityName.value) +
      "&address=" + encodeURIComponent(address.value);
    return fetch("/my/geocode/" + query, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (response) { return response.ok ? response.json() : null; })
      .catch(function () { return null; });
  }

  function find() {
    if (isOther() && cityName.value.trim().length < 2) {
      status.textContent = message("need-city");
      cityName.focus();
      return;
    }
    if (!mapLibrary) { noMap(); return; }  // без карты искать точку незачем: её найдёт сервер
    if (busy) { return; }
    busy = true;
    reset(message("search"));
    findButton.disabled = true;
    findInBrowser()
      .catch(function () { return findOnServer(); })
      .then(function (data) {
        busy = false;
        findButton.disabled = false;
        // ничего не нашлось — показываем карту страны, точку автор ставит сам
        var known = data && data.lat !== null && data.lat !== undefined;
        var entry = currentCountry();
        var view = entry && entry.view ? entry.view : [48.5, 19.0, 5];
        var point = known ? [data.lat, data.lng] : [view[0], view[1]];
        if (!showMap(point, known ? data.zoom : view[2])) { noMap(); return; }
        if (known && data.found) {
          // дом, улица или хотя бы центр города: метка стоит, автор её поправляет и подтверждает
          placeMarker(point);
          status.textContent = message(data.found === "house" ? "found" : data.found);
        } else {
          status.textContent = message("manual");
        }
      });
  }

  function addressChanged() {
    var has = address.value.trim() !== "";
    box.hidden = !has;
    if (!has) { reset(""); mapBox.hidden = true; return; }
    if (lat.value) { reset(message("changed")); }
  }

  findButton.addEventListener("click", find);
  address.addEventListener("input", addressChanged);
  address.addEventListener("change", function () { if (address.value.trim() && !lat.value) { find(); } });
  city.addEventListener("change", function () { if (address.value.trim()) { reset(message("changed")); } });
  cityName.addEventListener("change", function () { if (address.value.trim()) { reset(message("changed")); } });

  // при открытии: адрес уже есть (редактирование или форма вернулась с ошибкой)
  box.hidden = address.value.trim() === "";
  if (!box.hidden && lat.value && lng.value) {
    var saved = [parseFloat(lat.value), parseFloat(lng.value)];
    var checked = ok.checked;
    if (showMap(saved, 17)) { placeMarker(saved); ok.checked = checked; status.textContent = message("found"); }
  }

  // --- описание: сколько символов набрано из скольких можно ---
  var description = form.querySelector("textarea[name=description]");
  if (description) {
    var MIN_TEXT = 20;
    var MAX_TEXT = 1000;
    var counter = document.createElement("p");
    counter.className = "hint text-count";
    counter.setAttribute("aria-live", "polite");
    description.removeAttribute("maxlength");  // лишнее браузер обрезал бы молча; лучше показать счётчик
    description.parentNode.insertBefore(counter, description.nextSibling);
    var count = function () {
      var length = description.value.trim().replace(/[ \t]+/g, " ").length;
      counter.textContent = length + " / " + MAX_TEXT;
      counter.classList.toggle("text-count--bad", length > MAX_TEXT || (length > 0 && length < MIN_TEXT));
    };
    description.addEventListener("input", count);
    count();
  }
})();

// --- Отправка анкеты -------------------------------------------------------------------------------------
// Обычная отправка формы на телефоне ненадёжна. Анкету заполняют несколько минут, соединение с сайтом за это
// время закрывается, и браузер (чаще всего Safari на iPhone) вместо отправки показывает «потеряно сетевое
// соединение» — попытку он сам не повторяет, а человек остаётся с пустой страницей.
// Поэтому страница отправляет анкету сама:
//   • пока анкета открыта, изредка делает маленький запрос — соединение не «засыпает»;
//   • до отправки проверяет число и размер файлов и уменьшает фото (с телефона уходит в разы меньше данных);
//   • показывает, сколько отправлено, а при обрыве повторяет отправку — сервер второй раз её не сохранит;
//   • замечания к анкете показывает здесь же: введённое и выбранные файлы остаются на месте.
// Если что-то пошло не так в самом этом коде, анкета уходит обычным способом, как раньше.
(function () {
  var form = document.querySelector("[data-biz-form]");
  if (!form || !window.FormData || !window.XMLHttpRequest || !window.Promise || !window.fetch) { return; }
  if (typeof FormData.prototype.delete !== "function") { return; }  // очень старый браузер — обычная отправка

  var button = form.querySelector("button[type=submit]");
  var statusLine = form.querySelector("[data-send-status]");
  var errorBox = form.querySelector("[data-send-errors]");
  var photosInput = form.querySelector("input[name=photos]");
  var videosInput = form.querySelector("input[name=videos]");
  if (!button || !statusLine || !errorBox) { return; }

  var MB = 1024 * 1024;
  var maxPhotos = parseInt(form.getAttribute("data-max-photos"), 10) || 5;
  var maxVideos = parseInt(form.getAttribute("data-max-videos"), 10) || 2;
  var photoMb = parseInt(form.getAttribute("data-photo-mb"), 10) || 10;
  var videoMb = parseInt(form.getAttribute("data-video-mb"), 10) || 20;
  var PHOTO_SIDE = 2000;        // сервер потом уменьшит до 1600; больше слать незачем
  var PHOTO_QUALITY = 0.85;
  var KEEP_AS_IS = 700 * 1024;  // небольшое фото подходящего размера не трогаем
  var TRIES = 3;
  var commaDecimal = /^(ru|uk)/.test(document.documentElement.lang || "");

  // номер этой отправки: по нему сервер узнаёт повтор и не сохраняет анкету второй раз
  var submitId = (window.crypto && typeof window.crypto.randomUUID === "function")
    ? window.crypto.randomUUID()
    : String(Date.now()) + "-" + Math.random().toString(36).slice(2);
  var sending = false;

  function text(name, values) {
    var result = form.getAttribute("data-send-" + name) || "";
    Object.keys(values || {}).forEach(function (key) { result = result.split("{" + key + "}").join(values[key]); });
    return result;
  }

  function megabytes(bytes) {
    var value = (bytes / MB).toFixed(1);
    return commaDecimal ? value.replace(".", ",") : value;
  }

  function wait(ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); }
  function nothing() {}
  function chosen(input) { return input && input.files ? Array.prototype.slice.call(input.files) : []; }
  function each(selector, action) { Array.prototype.forEach.call(form.querySelectorAll(selector), action); }

  // --- соединение не должно «заснуть» ---
  // Маленький запрос браузер при обрыве повторяет сам и открывает свежее соединение; большая отправка после
  // него идёт уже по живому.
  function touch() {
    var request = fetch("/robots.txt?t=" + Date.now(), { cache: "no-store", credentials: "same-origin" }).then(nothing, nothing);
    return Promise.race([request, wait(8000)]);
  }
  setInterval(function () { if (!document.hidden && !sending) { touch(); } }, 120000);
  document.addEventListener("visibilitychange", function () { if (!document.hidden && !sending) { touch(); } });
  window.addEventListener("pageshow", function (event) { if (event.persisted && !sending) { touch(); } });

  // --- замечания ---
  function clearErrors() {
    errorBox.hidden = true;
    errorBox.textContent = "";
    each(".error-text", function (el) { el.parentNode.removeChild(el); });
    each(".field--error", function (el) { el.classList.remove("field--error"); });
    each(".form-errors:not([data-send-errors])", function (el) { el.parentNode.removeChild(el); });
  }

  function line(content) {
    var p = document.createElement("p");
    p.textContent = content;
    return p;
  }

  function reveal() {
    errorBox.hidden = false;
    try { errorBox.scrollIntoView({ block: "start", behavior: "smooth" }); } catch (e) { errorBox.scrollIntoView(true); }
    try { errorBox.focus({ preventScroll: true }); } catch (e) { /* фокус не обязателен */ }
  }

  function showMessage(content) {
    errorBox.textContent = "";
    errorBox.appendChild(line(content));
    reveal();
  }

  // rows: [{field, label, text}] — так же их присылает сервер
  function showErrors(rows) {
    errorBox.textContent = "";
    errorBox.appendChild(line(text("fix")));
    rows.forEach(function (row) {
      errorBox.appendChild(line((row.label ? row.label + ": " : "") + row.text));
      if (!row.field) { return; }
      var input = form.querySelector('[name="' + row.field + '"]');
      var holder = input && input.closest ? input.closest(".field") : null;
      if (!holder) { return; }
      holder.classList.add("field--error");
      var note = line(row.text);
      note.className = "error-text";
      holder.appendChild(note);
    });
    reveal();
  }

  function status(content) { statusLine.textContent = content; }

  function busy(on, content) {
    sending = on;
    button.disabled = on;
    status(on ? (content || "") : "");
  }

  // --- файлы ---
  function checkFiles(photos, videos) {
    var problems = [];
    var keptPhotos = form.querySelectorAll("input[name=remove_photo]:not(:checked)").length;
    var keptVideos = form.querySelectorAll("input[name=remove_video]:not(:checked)").length;
    if (keptPhotos + photos.length > maxPhotos) { problems.push({ field: "photos", label: "", text: text("many-photos") }); }
    if (keptVideos + videos.length > maxVideos) { problems.push({ field: "videos", label: "", text: text("many-videos") }); }
    videos.forEach(function (file) {
      if (file.size > videoMb * MB) {
        problems.push({ field: "videos", label: "", text: text("big-video", { name: file.name, size: megabytes(file.size), limit: videoMb }) });
      }
    });
    return problems;
  }

  // После долгого простоя вкладки браузер может потерять доступ к выбранному файлу — тогда вместо него ушла бы пустота.
  function readable(file) {
    return new Promise(function (resolve) {
      try {
        var reader = new FileReader();
        reader.onload = function () { resolve(true); };
        reader.onerror = reader.onabort = function () { resolve(false); };
        reader.readAsArrayBuffer(file.slice(0, 64));
      } catch (e) { resolve(true); }
    });
  }

  function picture(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () { resolve({ img: img, release: function () { URL.revokeObjectURL(url); } }); };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error("picture")); };
      img.src = url;
    });
  }

  // Телефону может не хватить памяти раскрыть большой снимок — тогда на холсте остаётся один сплошной цвет.
  // Такой результат не отправляем: пусть уйдёт исходный файл.
  function blank(canvas) {
    try {
      var probe = document.createElement("canvas");
      probe.width = probe.height = 16;
      var context = probe.getContext("2d");
      context.drawImage(canvas, 0, 0, 16, 16);
      var pixels = context.getImageData(0, 0, 16, 16).data;
      for (var i = 4; i < pixels.length; i += 4) {
        if (Math.abs(pixels[i] - pixels[0]) > 2 || Math.abs(pixels[i + 1] - pixels[1]) > 2 || Math.abs(pixels[i + 2] - pixels[2]) > 2) {
          return false;
        }
      }
      return true;
    } catch (e) { return true; }
  }

  // Фото → {blob, name}: уменьшенная копия в JPEG или сам файл, если уменьшать незачем или не получилось.
  function shrink(file) {
    var asIs = { blob: file, name: file.name };
    if (!/^image\/(jpeg|png)$/.test(file.type)) { return Promise.resolve(asIs); }
    return picture(file).then(function (loaded) {
      var img = loaded.img;
      var width = img.naturalWidth;
      var height = img.naturalHeight;
      var scale = width && height ? Math.min(1, PHOTO_SIDE / Math.max(width, height)) : 0;
      if (!scale || (scale === 1 && file.size <= KEEP_AS_IS)) { loaded.release(); return asIs; }
      var canvas = document.createElement("canvas");
      canvas.width = Math.max(1, Math.round(width * scale));
      canvas.height = Math.max(1, Math.round(height * scale));
      var context = canvas.getContext("2d");
      if (!context || !canvas.toBlob) { loaded.release(); return asIs; }
      context.fillStyle = "#ffffff";  // прозрачный PNG ложится на белый фон, как и на сервере
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(img, 0, 0, canvas.width, canvas.height);
      loaded.release();
      if (blank(canvas)) { return asIs; }
      return new Promise(function (resolve) {
        canvas.toBlob(function (blob) {
          canvas.width = canvas.height = 0;  // память отдаём сразу: на телефоне её мало
          var smaller = blob && blob.size && blob.size < file.size;
          resolve(smaller ? { blob: blob, name: file.name.replace(/\.[^.]*$/, "") + ".jpg" } : asIs);
        }, "image/jpeg", PHOTO_QUALITY);
      });
    }).then(null, function () { return asIs; });
  }

  // --- отправка ---
  function post(data) {
    return new Promise(function (resolve, reject) {
      var xhr = new XMLHttpRequest();
      var uploaded = false;
      xhr.open("POST", form.getAttribute("action") || window.location.href.split("#")[0], true);
      xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");
      xhr.setRequestHeader("Accept", "application/json");
      xhr.upload.onprogress = function (event) {
        if (event.lengthComputable && event.total) {
          status(text("progress", { n: Math.min(99, Math.floor(event.loaded / event.total * 100)) }));
        }
      };
      xhr.upload.onload = function () { uploaded = true; status(text("saving")); };
      xhr.onload = function () {
        // сервер перезапускается (идёт обновление сайта) — это тоже повод повторить
        if (xhr.status >= 502 && xhr.status <= 504) { reject({ uploaded: true }); } else { resolve(xhr); }
      };
      xhr.onerror = xhr.onabort = xhr.ontimeout = function () { reject({ uploaded: uploaded }); };
      xhr.send(data);
    });
  }

  function deliver(data, attempt) {
    return touch().then(function () { return post(data); }).then(null, function (failure) {
      if (attempt >= TRIES) { throw failure; }
      status(text("retry"));
      // Если анкета успела уйти целиком, потерялся только ответ: даём серверу её сохранить и спрашиваем снова —
      // повтор с тем же номером он не сохранит, а ответит «готово».
      return wait(failure && failure.uploaded ? 6000 : 1500).then(function () { return deliver(data, attempt + 1); });
    });
  }

  function finish(xhr) {
    var reply = null;
    try { reply = JSON.parse(xhr.responseText); } catch (e) { reply = null; }
    if (reply && reply.redirect && (reply.ok || !reply.errors)) { window.location.assign(reply.redirect); return; }
    busy(false);
    if (reply && reply.errors) { showErrors(reply.errors); return; }
    // вход устарел: вместо ответа пришла страница входа
    if (xhr.status === 200 && xhr.responseURL && xhr.responseURL.indexOf("/login") !== -1) {
      window.location.assign(xhr.responseURL);
      return;
    }
    showMessage(text("failed", { code: xhr.status || "?" }));
  }

  function plainSubmit() {
    form.setAttribute("data-plain-submit", "1");
    button.disabled = false;
    form.submit();
  }

  function start() {
    var photos = chosen(photosInput);
    var videos = chosen(videosInput);
    var files = photos.concat(videos);
    var answered = false;
    clearErrors();
    var problems = checkFiles(photos, videos);
    if (problems.length) { showErrors(problems); return; }
    busy(true, photos.length ? text("preparing") : text("progress", { n: 0 }));

    Promise.all(files.map(readable)).then(function (flags) {
      var lost = files.filter(function (file, index) { return !flags[index]; });
      if (lost.length) {
        throw { problems: [{ field: "", label: "", text: text("unreadable", { name: lost[0].name }) }] };
      }
      // фото уменьшаем по одному: раскрыть пять больших снимков сразу телефону не хватит памяти
      var ready = [];
      return photos.reduce(function (chain, file) {
        return chain.then(function () { return shrink(file); }).then(function (item) { ready.push(item); });
      }, Promise.resolve()).then(function () { return ready; });
    }).then(function (ready) {
      var tooBig = ready.filter(function (item) { return item.blob.size > photoMb * MB; });
      if (tooBig.length) {
        throw { problems: tooBig.map(function (item) {
          return { field: "photos", label: "", text: text("big-photo", { name: item.name, size: megabytes(item.blob.size), limit: photoMb }) };
        }) };
      }
      var data = new FormData(form);
      data.delete("photos");
      ready.forEach(function (item) { data.append("photos", item.blob, item.name); });
      data.append("submit_id", submitId);
      status(text("progress", { n: 0 }));
      return deliver(data, 1);
    }).then(function (xhr) {
      answered = true;
      finish(xhr);
    }).then(null, function (failure) {
      if (failure instanceof Error) {
        // ошибка в самом коде страницы: до ответа сервера отправляем по-старому, после — анкета могла сохраниться
        if (!answered) { plainSubmit(); return; }
        busy(false);
        showMessage(text("failed", { code: "?" }));
        return;
      }
      busy(false);
      if (failure && failure.problems) { showErrors(failure.problems); } else { showMessage(text("lost")); }
    });
  }

  form.addEventListener("submit", function (event) {
    if (form.getAttribute("data-plain-submit") === "1") { return; }
    event.preventDefault();
    if (sending) { return; }
    try { start(); } catch (e) { plainSubmit(); }
  });
})();

// Выбор категории в два шага: раздел, потом до трёх его подразделов. Без JavaScript видны все подразделы,
// сервер берёт только отмеченные в выбранном разделе.
(function () {
  var form = document.querySelector("[data-biz-form]");
  var box = form && form.querySelector("[data-subcats]");
  var section = form && form.querySelector("[name=section]");
  if (!box || !section) { return; }
  var max = parseInt(box.getAttribute("data-max"), 10) || 3;
  var groups = box.querySelectorAll("[data-section]");
  var empty = box.querySelector("[data-subcats-empty]");
  box.classList.add("is-live");

  function current() {
    for (var i = 0; i < groups.length; i++) {
      if (groups[i].getAttribute("data-section") === section.value) { return groups[i]; }
    }
    return null;
  }

  // не больше трёх отметок: остальные пункты гаснут; «Другое» — отдельно от подразделов
  function limit(group) {
    if (!group) { return; }
    var boxes = group.querySelectorAll("input[type=checkbox]");
    var ticked = 0;
    for (var i = 0; i < boxes.length; i++) {
      if (boxes[i].checked && !boxes[i].hasAttribute("data-other")) { ticked++; }
    }
    for (var j = 0; j < boxes.length; j++) {
      var off = !boxes[j].checked && !boxes[j].hasAttribute("data-other") && ticked >= max;
      boxes[j].disabled = off;
      boxes[j].parentNode.classList.toggle("is-off", off);
    }
  }

  function show() {
    var group = current();
    for (var i = 0; i < groups.length; i++) {
      var mine = groups[i] === group;
      groups[i].hidden = !mine;
      if (!mine) {  // отметки в другом разделе не нужны
        var boxes = groups[i].querySelectorAll("input[type=checkbox]");
        for (var j = 0; j < boxes.length; j++) { boxes[j].checked = false; boxes[j].disabled = false; }
      }
    }
    // у раздела без подразделов («Другая работа») выбирать больше нечего
    box.hidden = !!section.value && !group;
    if (empty) { empty.hidden = !!section.value; }
    limit(group);
  }

  box.addEventListener("change", function (event) {
    var input = event.target;
    if (!input || input.type !== "checkbox") { return; }
    var group = current();
    if (!group) { return; }
    if (input.checked) {
      var boxes = group.querySelectorAll("input[type=checkbox]");
      for (var i = 0; i < boxes.length; i++) {
        var other = boxes[i].hasAttribute("data-other");
        // «Другое» снимает подразделы, подраздел снимает «Другое»
        if (boxes[i] !== input && (input.hasAttribute("data-other") ? !other : other)) { boxes[i].checked = false; }
      }
    }
    limit(group);
  });
  section.addEventListener("change", show);
  show();
})();
