// Анкета заведения: название города для «Другого города» и подтверждение места на карте.
(function () {
  var form = document.querySelector("[data-biz-form]");
  if (!form) { return; }

  var city = form.querySelector("[name=city]");
  var cityName = form.querySelector("[name=city_name]");
  var cityNameBox = form.querySelector("[data-city-name]");
  var address = form.querySelector("[name=address]");
  var others = (form.getAttribute("data-other-cities") || "").split(",");

  function isOther() { return others.indexOf(city.value) !== -1; }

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

  function message(name) { return box.getAttribute("data-msg-" + name) || ""; }

  function setPoint(point) {
    lat.value = point.lat.toFixed(6);
    lng.value = point.lng.toFixed(6);
    confirmBox.hidden = false;
  }

  function placeMarker(point) {
    if (!marker) {
      marker = L.marker(point, { draggable: true }).addTo(map);
      marker.on("dragend", function () { setPoint(marker.getLatLng()); ok.checked = false; });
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
      map.on("click", function (e) { placeMarker(e.latlng); ok.checked = false; });
    } else {
      map.setView(center, zoom);
    }
    map.invalidateSize();
    return true;
  }

  function reset(text) {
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
        var point = known ? [data.lat, data.lng] : [47.16, 19.5];
        if (!showMap(point, known ? data.zoom : 7)) { status.textContent = ""; return; }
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
})();
