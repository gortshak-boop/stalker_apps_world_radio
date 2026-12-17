// Language priority: explicit user choice, portal URL, receiver, browser.
function localeCode(raw) {
  var key = String(raw || "").toLowerCase().split(/[-_.@ ]/)[0];
  return /^(uk|ua|ukr|ukrainian)$/.test(key) ? "uk" :
    /^(ru|rus|russian)$/.test(key) ? "ru" :
    /^(en|eng|english)$/.test(key) ? "en" : "";
}
function detectLanguage() {
  var m = location.search.match(/[?&](?:lang|language|locale)=([^&]+)/i), code;
  try { code = localeCode(m && decodeURIComponent(m[1])); } catch (e) {}
  if (code) return code;
  try { code = localeCode(device().GetUILanguage()); } catch (e) {}
  if (code) return code;
  try { code = localeCode(device().GetEnv("language")); } catch (e) {}
  if (code) return code;
  try { code = localeCode(device().GetEnv("lang")); } catch (e) {}
  if (code) return code;
  try {
    m = document.cookie.match(/(?:^|;\s*)(?:stb_lang|language|locale|lang)=([^;]+)/);
    code = localeCode(m && decodeURIComponent(m[1]));
  } catch (e) {}
  return code || localeCode(navigator.language) || "uk";
}
var modes = ["auto","uk","en","ru"], mode = "auto", language, ui, genreNames;
try { mode = localStorage["wr.language"] || "auto"; } catch (e) {}
if (modes.indexOf(mode)<0) mode = "auto";
var labels = {
 uk: "Усі станції|Україна|Країни|Жанри|Настрій|Обране|Недавні|Пошук|Ранок|У дорозі|Концентрація|П’ятниця|Відпочинок|Джаз|Ретро||Пам’ять недоступна|Відкрити|Список порожній|Назва або жанр|Помилка зупинки MAG|Зупинено|● У ефірі|Потік недоступний|Підключення…|Потік передано MAG|Помилка відтворення|Помилка плеєра|Сон · | хв　|Вибрати|Стоп|Назад|Мова|Авто|Виберіть станцію|Сон|Поп|Рок|Джаз|Танцювальна|Класика|Електронна|Новини|Релакс|Хіти|Хаус|Ретро|Метал",
 en: "All stations|Ukraine|Countries|Genres|Mood|Favorites|Recent|Search|Morning|Driving|Focus|Friday|Relax|Jazz|Retro||Storage unavailable|Open|Nothing here yet|Station or genre|MAG stop error|Stopped|● On air|Stream unavailable|Connecting…|Sent to MAG|Playback failed|Player error|Sleep · | min　|Select|Stop|Back|Language|Auto|Choose a station|Sleep|Pop|Rock|Jazz|Dance|Classical|Electronic|News|Chill|Hits|House|Oldies|Metal",
 ru: "Все станции|Украина|Страны|Жанры|Настроение|Избранное|Недавние|Поиск|Утро|В дороге|Концентрация|Пятница|Отдых|Джаз|Ретро||Память недоступна|Открыть|Список пуст|Название или жанр|Ошибка остановки MAG|Остановлено|● В эфире|Поток недоступен|Подключение…|Поток передан MAG|Ошибка воспроизведения|Ошибка плеера|Сон · | мин　|Выбрать|Стоп|Назад|Язык|Авто|Выберите станцию|Сон|Поп|Рок|Джаз|Танцевальная|Классика|Электронная|Новости|Релакс|Хиты|Хаус|Ретро|Метал"
};
var countryLabels = {
 en:"Ukraine|Poland|Germany|France|United Kingdom|United States|Canada|Italy|Spain|Netherlands|Austria|Czechia|Japan|Brazil|Türkiye|Australia|Sweden|Switzerland|Romania|Slovakia|Lithuania|Greece|India|Chile|China|Malaysia|Belgium|Finland|UAE|Algeria|Iran|Ethiopia|Hungary",
 ru:"Украина|Польша|Германия|Франция|Великобритания|США|Канада|Италия|Испания|Нидерланды|Австрия|Чехия|Япония|Бразилия|Турция|Австралия|Швеция|Швейцария|Румыния|Словакия|Литва|Греция|Индия|Чили|Китай|Малайзия|Бельгия|Финляндия|ОАЭ|Алжир|Иран|Эфиопия|Венгрия"
};
var lastStatus = 0;
function translate() {
  var moodIndex = tab === 4 ? moods.indexOf(filter) : -1;
  language = mode === "auto" ? detectLanguage() : mode;
  document.documentElement.lang = language;
  ui = labels[language].split("|");
  menus = ui.slice(0,8).concat(words[language][0]);
  moods = ui.slice(8,15).concat({
    uk:["Спорт","Романтика","Вечір","Для сну","Для дітей"],
    ru:["Спорт","Романтика","Вечер","Для сна","Для детей"],
    en:["Workout","Romance","Evening","Sleep","Kids"]
  }[language]);
  var sourceMoods=moods;
  moods=moodOrder.map(function(i){return sourceMoods[i];});
  genreNames = genreList.map(function(g){return g[{uk:1,en:2,ru:3}[language]];});
  if (moodIndex >= 0) filter = moods[moodIndex];
  if(typeof territories!=="undefined")Object.keys(territories[language]).forEach(function(c){if(c) countries[c]=territories[language][c];});
  var translated = (countryLabels[language] || "").split("|");
  names.forEach(function(n,i){countries[n.slice(0,2)] = translated[i] || n.slice(3);});
  el("language").textContent = "0  " + ui[33] + " · " + (mode==="auto" ? ui[34]+" " : "") + language.toUpperCase();
  el("keys").innerHTML = ["OK","F1","F2","F3","F4","BACK"].map(function(k,i){
    return "<b>"+k+"</b> "+[ui[30],ui[31],ui[5]+" ±",ui[7],ui[36],ui[32]][i];
  }).join("　　 ");
  if (!current) el("song").textContent = ui[35];
  if (lastStatus) statusText(lastStatus);
}
function changeLanguage() {
  mode = modes[(modes.indexOf(mode)+1)%modes.length];
  try { localStorage["wr.language"] = mode; } catch(e) {}
  translate(); tick(); render();
}
function displayName(value) {
  return countries[value] || genreNames[genres.indexOf(value)] || value;
}
var unavailableLogo={};
function artwork(s) {
  var id = logoMap[s[3]];
  var remote=!id&&!unavailableLogo[s.number]&&remoteLogos.charAt(s.number-1)==="1";
  var src=id?"img/stations/"+id+".png":remote?catalogBase+"logo.php?id="+(s.number-1):"img/brand.png";
  return '<img class="'+(id||remote?'station':'defaultMark')+'" src="'+src+'" onerror="this.onerror=null;unavailableLogo['+s.number+']=true;this.className=\'defaultMark\';this.src=\'img/brand.png\'" alt="">';
}
