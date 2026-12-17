function el(id) {
  return document.getElementById(id);
}
function resize() {
  var t = "scale(" + innerWidth / 1280 + "," + innerHeight / 720 + ")",
    s = document.getElementsByTagName("main")[0].style;
  s.transform = s.webkitTransform = t;
}
window.onresize = resize;
resize();
var menus, moods = [], ids = ["morning", "drive", "focus", "friday", "chill", "jazz", "retro","sport","love","evening","sleep","kids"];
var themes=[/morning|breakfast|acoustic/,/road trip|driving|classic rock/,/focus|study|lofi|lo-fi|minimal/,/party|disco|club dance/,/relax|chillout|downtempo/,/jazz/,/retro|oldies|80s|90s/,/fitness|workout|gym|running|high energy/,/romantic|love songs|ballad/,/lounge|smooth|bossa nova/,/sleep|meditation|nature sounds|ambient/,/children|kids|lullaby|дитяч/];
var moodOrder=[0,1,2,7,3,6,5,8,9,4,10,11];
function moodMatch(s,i){i=moodOrder[i];return s[4].indexOf(ids[i])>=0 || themes[i].test(s[2]);}
var countries = {},
  genres = genreList.map(function(g){return g[0];});
var visiblePage="", menuState="";
var names =
  "UA Україна|PL Польща|DE Німеччина|FR Франція|GB Велика Британія|US США|CA Канада|IT Італія|ES Іспанія|NL Нідерланди|AT Австрія|CZ Чехія|JP Японія|BR Бразилія|TR Туреччина|AU Австралія|SE Швеція|CH Швейцарія|RO Румунія|SK Словаччина|LT Литва|GR Греція|IN Індія|CL Чилі|CN Китай|MY Малайзія|BE Бельгія|FI Фінляндія|AE ОАЕ|DZ Алжир|IR Іран|ET Ефіопія|HU Угорщина".split(
    "|"
  );
names.forEach(function (n) {
  countries[n.slice(0, 2)] = n.slice(3);
});
function read(k) {
  try {
    return JSON.parse(localStorage["wr." + k] || "[]");
  } catch (e) {
    return [];
  }
}
function save(k, v) {
  try {
    localStorage["wr." + k] = JSON.stringify(v);
  } catch (e) {
    storageWarning(k);
  }
}
var fav = favoriteStore.load(),
  recent = read("recent"),
  tab = 0,
  left = false,
  pos = 0,
  filter = "",
  rows = [],
  current = null,
  a = el("audio"),
  mag = device(),
  timer = 0,
  query = "",
  groups = false;
// Restore the last selected stream without starting playback.
if (recent.length) {
  for (var r = 0; r < stations.length; r++) {
    if (stations[r][3] === recent[0]) { pos = r; break; }
  }
}
tracks=read("tracks");
translate();
function esc(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}
var pageSize = 12, lastKey="", cachedRows=[];
stations.forEach(function(s,i){s.number=i+1;});
if(typeof flags==="undefined")window.flags=Object.keys(countries);

function render() {
  groups = tab >= 2 && tab <= 4 && !filter;
  var key=JSON.stringify([tab,filter,query,language]);
  if(tab===0)rows=stations;
  else if(key===lastKey && tab!==5 && tab!==6)rows=cachedRows;
  else {
  var needle=query.toLowerCase(), matches={};
  if(tab===7 && needle)genreNames.forEach(function(label,i){
    if(label.toLowerCase().indexOf(needle)>=0)genreIndex[genres[i]].forEach(function(id){matches[id]=true;});
  });
  rows = groups
    ? [Object.keys(countries), genres, moods][tab - 2]
    : tab===3 ? genreIndex[filter].map(function(id){return stations[id];})
    : stations.filter(function (s) {
        switch (tab) {
          case 1:
            return s[1] == "UA";
          case 2:
            return s[1] == filter;

          case 4:
            return moodMatch(s,moods.indexOf(filter));
          case 5:
            return fav.indexOf(s[3]) >= 0;
          case 6:
            return recent.indexOf(s[3]) >= 0;
          case 7:
            if(!needle || (s[0]+" "+s[2]).toLowerCase().indexOf(needle)>=0)return true;
            return !!matches[s.number-1];
        }
        return true;
      });
  lastKey=key;cachedRows=rows;
  }
  if (tab == 6)
    rows.sort(function (x, y) {
      return recent.indexOf(x[3]) - recent.indexOf(y[3]);
    });
  pos = Math.max(0, Math.min(pos, rows.length - 1));
  var start = Math.floor(pos / pageSize) * pageSize,
    html = "";
  menus.forEach(function (n, i) {
    html +=
      '<div onclick="choose(' +
      i +
      ')" class="' +
      (i == tab ? (left ? "focus" : "active") : "") +
      '">' +
      n +
      "</div>";
  });
  if(menuState!==html){menuState=html;el("menu").innerHTML=html;}
  el("title").textContent =
    displayName(filter) || menus[tab] + (tab == 7 ? " · " + query : "");
  el("count").textContent = rows.length ? pos + 1 + " / " + rows.length : "";
  var page=JSON.stringify([key,start,current&&current.number,tab===5||tab===6?rows.slice(start,start+pageSize).map(function(s){return s.number;}):null,fav]);
  if(visiblePage===page){
    var cards=el("grid").getElementsByTagName("article");
    for(var c=0;c<cards.length;c++){
      var css=(groups?"group ":"")+(!left && start+c===pos?"focus":"")+(!groups && rows[start+c]===current?" playing":"");
      if(cards[c].className!==css)cards[c].className=css;
    }
    return;
  }
  visiblePage=page;
  html = "";
  for (var i = start; i < Math.min(rows.length, start + pageSize); i++) {
    var s = rows[i],
      name = groups ? displayName(s) : s[0],
      sub = groups
        ? ui[17]
        : s[1] + " · " + s[5] + (fav.indexOf(s[3]) >= 0 ? " ★" : "");
    if(groups){html+=category(s,i,name);continue;}
    sub = s.number+" · "+(s[5]||s[1]);
    html +=
      '<article onclick="selectRow(' +
      i +
      ')" class="' +
      (!left && i == pos ? "focus" : "") + (s === current ? " playing" : "") +
      '"><i class="brandTile">' + artwork(s) +
      "</i><strong>" +
      esc(name) +
      "</strong><span>" +
      (current === s ? "▂▅▇  " : "") + flag(s[1]) + esc(sub) + (fav.indexOf(s[3])>=0?'<b class="heart">♥</b>':"") +
      "</span></article>";
  }
  el("grid").innerHTML = html || ui[18];
}
function choose(i) {
  if(i===8){
    var pool=stations.length, pick=Math.floor(Math.random()*pool);
    if(stations[pick]===current)pick=(pick+1)%pool;
    choose(0);selectRow(pick);return;
  }
  if(i===7){
    typing=true;layout=language;draft=query;cursor=0;
    el("overlay").style.display="block";keyboard();return;
  }
  tab = i;
  left = false;
  filter = "";
  pos = 0;

  render();
}
function statusText(t) {
  el("meter").className=(t===22||t===25)?"moving":"";
  el("detail").innerHTML=current?flag(current[1])+esc([countries[current[1]],current[5],"№ "+(stations.indexOf(current)+1)].filter(Boolean).join(" · ")):"";
  lastStatus = t;
  if(t===23||t===26||t===27){cancelTrack();el("song").textContent=current?current[0]:ui[35];}
  if(t===22||t===25)paintPlayer();
  el("status").textContent = ui[t===25?22:t];
}
function stop() {
  stopAttempt();choice=0;streamIndex=-1;
  cancelTrack();
  current = null;
  el("cover").className="";el("cover").innerHTML = "♫";
  el("song").textContent = ui[35];
  if (mag) { try { mag.Stop(); } catch (err) { statusText(20); return; } }
  else {
    a.pause();
    a.removeAttribute("src");
    a.load();
  }
  statusText(21);
}
function selectRow(i) {
  left = false;
  pos = i;
  var s = rows[i];
  if (!s) return render();
  if (groups) {
    filter = s;
    pos = 0;
    return render();
  }
  if (current) stop();
  idleAt=Date.now();
  current = s;
  el("cover").className="brandTile";el("cover").innerHTML=artwork(s);
  el("song").textContent = s[0];
  playStream(0);
  try {
    recent = [s[3]]
      .concat(
        recent.filter(function (u) {
          return u != s[3];
        })
      )
      .slice(0, 40);
    save("recent", recent);
  } catch (e) {
    statusText(27);
  }
  render();
}
function tick() {
  var d = new Date();
  if (timer && +d >= timer) {
    timer = 0;
    stop(); render();
  }
  el("clock").textContent =
    (timer ? ui[28] + Math.ceil((timer - d) / 60000) + ui[29] : "") +
    d.toTimeString().slice(0, 5);
  playerTick();
}
setInterval(tick, 1000);
tick();
function back() {
  if (!left) {
    if (filter) {
      pos=Math.max(0,[Object.keys(countries),genres,moods][tab-2].indexOf(filter));
      filter="";return;
    }
    else left = true;
    pos = 0;
  } else {
    stop();
    detachMenu();
    if(closeRadio())return;
    var m = location.search.match(/[?&]referrer=([^&]+)/),
      target = document.createElement("a");
    try {
      target.href = m ? decodeURIComponent(m[1]) : document.referrer;
    } catch (err) {
      history.back();
      return;
    }
    if (target.protocol === location.protocol && target.host === location.host &&
        target.pathname !== location.pathname && /^https?:$/.test(target.protocol)) {
      location.replace(target.href);
    } else history.back();
  }
}
document.onkeydown = function (e) {
  var k = remoteCode(e);
  if(k>=48&&k<=57)digitAt=Date.now();
  if(full&&!sleeping&&k>=48&&k<=57)hidePlayer();
  if(playerKey(k)){e.preventDefault();return;}
  if(inputKey(e,k)){e.preventDefault();return;}
  if (k === 48 || k === 96) { e.preventDefault(); changeLanguage(); return; }
  switch (k) {
    case 38:
    case 40:
      var d = k == 38 ? -1 : 1;
      if (left) {
        tab = (tab + d + menus.length) % menus.length;
        pos = 0;
        filter = "";
      } else pos += 3 * d;
      break;
    case 37:
      if (left || pos % 3 == 0) {
        left = true;
        filter = "";
        pos = 0;
      } else pos--;
      break;
    case 39:
      if (left) {choose(tab);return e.preventDefault();}
      else pos++;
      break;
    case 33:
      pos -= pageSize;
      break;
    case 34:
      pos += pageSize;
      break;
    case 13:
      if (left) choose(tab);
      else selectRow(pos);
      break;
    case 8:
    case 27:
    case 461:
    case 10009:
      back();
      break;
    case 112:
    case 403:
    case 413:
      stop();
      break;
    case 113:
    case 404:
      if (!left && !groups && rows[pos]) {
        var u = rows[pos][3],
          j = fav.indexOf(u);
        if (j < 0) fav.push(u);
        else fav.splice(j, 1);
        if(!favoriteStore.write(fav))storageWarning("fav");
      }
      break;
    case 114:
    case 405:
      choose(7);
      break;

    default:
      return;
  }
  e.preventDefault();
  render();
};
render();
