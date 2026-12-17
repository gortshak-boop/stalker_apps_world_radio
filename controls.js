var words = {
 uk:["Випадкова","Пробіл","Стерти","Очистити","Станція","Немає станції","Потоки"],
 ru:["Случайная","Пробел","Стереть","Очистить","Станция","Нет станции","Потоки"],
 en:["Shuffle","Space","Delete","Clear","Station","No station","Streams"]
};
var letters = {
 uk:"АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ",
 ru:"АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ",
 en:"ABCDEFGHIJKLMNOPQRSTUVWXYZ"
};
var typing=false, layout, draft, cursor, keys, digits="", numberTimer;
function keyboard() {
  var w=words[language], next={uk:"en",en:"ru",ru:"uk"}[layout];
  keys=(letters[layout]+"0123456789.-'").split("");
  var buttons=keys.length;
  keys.push(next.toUpperCase(),w[1],w[2],w[3],menus[7]);
  el("panel").innerHTML='<h2>'+menus[7]+'</h2><div id="draft">'+esc(draft||ui[19])+'</div>'+
    keys.map(function(k,i){
      return (i===buttons?'<br>':'')+'<button class="'+(i===cursor?'chosen ':'')+(i>=buttons?'action':'')+'" onclick="pressKey('+i+')">'+esc(k)+'</button>';
    }).join("");
}
function pressKey(i) {
  cursor=i;
  var action=i-keys.length+5;
  if(action===0){layout=keys[i].toLowerCase();cursor=0;}
  else if(action===1)draft+=" ";
  else if(action===2)draft=draft.slice(0,-1);
  else if(action===3)draft="";
  else if(action===4){
    query=draft.trim(); typing=false; el("overlay").style.display="none";
    tab=7;left=false;pos=0;filter="";render();return;
  } else draft+=keys[i];
  draft=draft.slice(0,40);keyboard();
}
function inputKey(e,k) {
  var backKey=k===27||k===461||k===10009||k===8;
  if (typing) {
    var end=keys.length-5;
    if(backKey && !(k===8 && draft)){typing=false;el("overlay").style.display="none";return true;}
    if(k===8)draft=draft.slice(0,-1);
    else if(k===13){pressKey(cursor);return true;}
    else if(k===37)cursor=(cursor+keys.length-1)%keys.length;
    else if(k===39)cursor=(cursor+1)%keys.length;
    else if(k===38)cursor=cursor>=end?Math.min(end-1,Math.floor((end-1)/10)*10+(cursor-end)*2):cursor<10?end+Math.floor(cursor/2):cursor-10;
    else if(k===40)cursor=cursor>=end?(cursor-end)*2:cursor+10>=end?end+Math.floor(cursor%10/2):cursor+10;
    else if(k===405||k===114){pressKey(end+4);return true;}
    else if(e.key && e.key.length===1)draft=(draft+e.key).slice(0,40);
    keyboard();return true;
  }
  var n=k>=96&&k<=105?k-96:k-48;
  if(n>=0&&n<=9&&(digits||n)){
    digits=(digits+String(n)).slice(-5);
    clearTimeout(numberTimer);
    el("number").textContent=words[language][4]+" "+digits+" · OK";
    numberTimer=setTimeout(function(){if(digits)inputKey({},13);},3000);
    return true;
  }
  if(digits){
    var index=Number(digits)-1;digits="";clearTimeout(numberTimer);el("number").textContent="";
    if(k===13){
      if(index>=0&&index<stations.length){choose(0);selectRow(index);}
      else {el("number").textContent=words[language][5];numberTimer=setTimeout(function(){el("number").textContent="";},1500);}
      return true;
    }
    if(backKey)return true;
  }
  return false;
}
function flag(code){
  return code && countries[code]?'<img class="flag" src="img/flags/'+code.toLowerCase()+'.png" alt="'+code+'">':"";
}
var art=["disc-3","guitar","music-2","disco-ball","piano","audio-lines","newspaper","waves","star","headphones","radio","cassette-tape","sunrise","car-front","target","party-popper","sunset","drum","turntable","audio-lines","music-2","sunset","waves","star"];
var colors=["#a73870","#ae442b","#8c5421","#6449b3","#31538b","#166684","#11645d","#376c94","#984566","#486599","#9a6324","#5f4991"];
var totals={};
function category(s,i,name){
  var j=tab===4?moodOrder[i]+12:i, id=tab+"-"+i;
  if(tab===3)totals[id]=genreIndex[s].length;
  if(totals[id]===undefined)totals[id]=stations.filter(function(st){
    return tab===2?st[1]===s:moodMatch(st,i);
  }).length;
  var image=tab===2?flag(s):'<img class="art" src="img/art/'+art[tab===3?[8,0,1,1,11,18,8,0,3,9,5,17,5,9,18,2,1,17,1,4,7,9,7,1,1,15,17,2,3,18,1,0,11,1,8,2,14,8,15,6,10][i]:j]+'.svg" alt="">';
  return '<article onclick="selectRow('+i+')" class="group '+(!left&&i===pos?'focus':'')+'" style="background-color:'+colors[j%12]+'">'+image+'<strong'+(name.length>14?' class="longLabel"':'')+'>'+esc(name)+'</strong><span>'+words[language][6]+' · '+totals[id]+'</span></article>';
}
