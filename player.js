var historyOffset=0, full=false, sleeping=false, idleAt=Date.now(), sleepIndex=0, durations=[0,15,30,60,90,120],
    track=null, poll=null, request=null, serial=0, tracks=[], previousHit=0;
var playerWords={
 uk:["Історія композицій","Очікуємо дані станції","Вимкнути","Повернутися","Таймер сну","Плеєр","Немає записів"],
 en:["Track history","Waiting for station data","Off","Back","Sleep timer","Player","No tracks yet"],
 ru:["История треков","Ожидание данных станции","Выключить","Назад","Таймер сна","Плеер","Нет записей"]
};
function cancelTrack(){
  serial++;clearTimeout(poll);
  if(request){request.onreadystatechange=null;request.abort();request=null;}
  track=null;previousHit=0;full=false;idleAt=Date.now();
  el("stage").style.display="none";
}
function pollTrack(){
  var s=current, run=serial;
  if(!s)return;
  var x=request=new XMLHttpRequest();
  x.open("GET",catalogBase+"now.php?id="+streamIndex,true);
  x.timeout=13000;
  x.onreadystatechange=function(){
    if(run!==serial||x.readyState!==4||current!==s)return;
    var data=null;
    try{if(x.status===200)data=JSON.parse(x.responseText);}catch(e){}
    if(data && typeof data.artist==="string" && typeof data.title==="string"){
      var now=new Date();
      previousHit=Date.now();
      if(!track || data.artist!==track.artist || data.title!==track.title){
        tracks.unshift({artist:data.artist,title:data.title,station:s[0],time:now.toTimeString().slice(0,5)});
        tracks=tracks.slice(0,30);save("tracks",tracks);
      }
      track=data;
    }else if(Date.now()-previousHit>60000)track=null;
    request=null;paintPlayer();poll=setTimeout(pollTrack,30000);
  };
  x.send(null);
}
function picture(){
  if(!current)return "";
  var logo=artwork(current);
  if(track && /^now\.php\?id=\d+&art=[a-f0-9]{40}$/.test(track.image||"")){
    return logo+'<img class="album" referrerpolicy="no-referrer" src="'+esc(catalogBase+track.image)+'" onerror="this.style.display=\'none\'" alt="">';
  }
  return logo;
}
function setPicture(id,html){
  var node=el(id);
  if(node.radioPicture!==html || !node.getElementsByTagName("img").length){
    node.radioPicture=html;node.innerHTML=html;
  }
}
function paintPlayer(){
  if(!current)return;
  var s=current, w=playerWords[language], pic=picture(), line=track?track.artist+" — "+track.title:s[0];
  setPicture("cover",pic);
  el("song").textContent=line;
  el("detail").innerHTML=flag(s[1])+esc([track?s[0]:countries[s[1]],qualityText(),"№ "+(stations.indexOf(s)+1),"OK · "+w[5]].filter(Boolean).join(" · "));
  if(!full)return;
  setPicture("ambient",pic);
  setPicture("sleeve",pic);
  el("source").innerHTML=flag(s[1])+esc(s[0])+"　·　"+esc(qualityText());

  el("track").textContent=track?track.title:s[0];
  el("artist").textContent=track?track.artist:w[1];
  var begin=track?1:0;
  historyOffset=Math.min(historyOffset,Math.max(0,tracks.length-begin-4));
  el("historyTitle").textContent=w[0]+(tracks.length-begin>4?"    ↑ ↓  "+(historyOffset+1)+" / "+(tracks.length-begin):"");
  el("historyRows").innerHTML=tracks.slice(begin+historyOffset,begin+historyOffset+4).map(function(row){
    return '<div><b>'+esc(row.time)+'</b> '+esc(row.artist+" — "+row.title)+'</div>';
  }).join("")||w[6];
  function hint(style,key,label){
    return '<span class="hint"><b class="'+style+'">'+key+'</b>'+esc(label)+'</span>';
  }
  el("return").innerHTML=hint("exitKey","OK / BACK",w[3])+hint("stopKey","F1",ui[31])+
    (alternatives(s).length?hint("streamKey","F3",streamWords[language][1]+" "+(choice+1)+"/"+(alternatives(s).length+1)):"")+
    hint("sleepKey","F4",w[4])+
    hint("menuKey","MENU",{uk:"Головне меню",ru:"Главное меню",en:"Main menu"}[language]);
  el("stageClock").textContent=el("clock").textContent;
}
function showPlayer(){
  if(!current || (lastStatus!==22 && lastStatus!==25))return;
  historyOffset=0;full=true;el("stage").style.display="block";paintPlayer();
}
function hidePlayer(){
  idleAt=Date.now();full=false;el("stage").style.display="none";
}
function drawTimer(){
  var w=playerWords[language];
  el("timerBox").innerHTML="<h2>"+w[4]+"</h2>"+durations.map(function(n,i){
    return '<button onclick="setSleep('+i+')" class="'+(sleepIndex===i?"chosen":"")+'">'+(n?n+ui[29]:w[2])+"</button>";
  }).join("");
}
function setSleep(i){
  timer=i?Date.now()+durations[i]*60000:0;
  closeSleep();tick();
}
function closeSleep(){
  sleeping=false;el("sleep").style.display="none";idleAt=Date.now();
}
function openSleep(){
  sleeping=true;sleepIndex=timer?0:2;el("sleep").style.display="block";drawTimer();
}
function playerKey(k){
  idleAt=Date.now();
  if(typing||digits)return false;
  var blue=k===115||k===406, stopKey=k===112||k===403||k===413;
  if(sleeping){
    if(stopKey){closeSleep();return false;}
    if(k===13)setSleep(sleepIndex);
    else if(blue||k===8||k===27||k===461||k===10009)closeSleep();
    else if(k>=37&&k<=40){
      sleepIndex=(sleepIndex+6+({37:-1,38:-3,39:1,40:3})[k])%6;drawTimer();
    }
    return true;
  }
  if(blue){openSleep();return true;}
  if(full&&(k===38||k===40)){historyOffset=Math.max(0,historyOffset+(k===38?-1:1));paintPlayer();return true;}
  if(full && (k===114||k===405) && alternatives(current).length){playStream((choice+1)%(alternatives(current).length+1));return true;}
  if(full && (k===37 || k===39)){
    var index=rows.indexOf(current);
    if(index<0 || tab===6){choose(0);index=current.number-1;}
    var next=(index+(k===37?-1:1)+rows.length)%rows.length;
    hidePlayer();selectRow(next);showPlayer();return true;
  }
  if(full){hidePlayer();return !stopKey;}
  if(current && (k===457||k===73||(k===13&&!left&&rows[pos]===current&&(lastStatus===22||lastStatus===25)))){
    showPlayer();return true;
  }
  return false;
}
function playerTick(){
  if(full)el("stageClock").textContent=el("clock").textContent;
  else if(current&&!typing&&!sleeping&&!digits&&Date.now()-idleAt>=90000)showPlayer();
}
