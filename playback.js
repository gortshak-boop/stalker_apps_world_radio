// Keep the selected station number and favorites stable when changing streams.
var streamIndex=-1, choice=0, attempt=0, waiting=null;
var streamWords={
  uk:["Резерв","Потік","кбіт/с","Є у перевірці Radio Browser","Немає підтвердження Radio Browser"],
  ru:["Резерв","Поток","кбит/с","Есть в проверке Radio Browser","Нет подтверждения Radio Browser"],
  en:["Backup","Stream","kbps","Listed as working by Radio Browser","Unconfirmed by Radio Browser"]
};
function alternatives(s){return s && backups[s.number-1] || [];}
function qualityText(){
  var w=streamWords[language], s=stations[streamIndex]||current;
  if(!s)return "";
  var rate=bitrates[s.number-1];
  return [s[5],rate?rate+" "+w[2]:"",choice?w[0]+" "+choice:""].filter(Boolean).join(" · ");
}
function stopAttempt(){
  attempt++;clearTimeout(waiting);a.onerror=null;a.onplaying=null;
}
function playStream(n){
  var selected=current, options=alternatives(selected), wasFull=full;
  if(!selected)return;
  stopAttempt();
  if(n!==0||wasFull||choice!==0){
    cancelTrack();
    if(mag){try{mag.Stop();}catch(ignore){}}
    else a.pause();
  }
  choice=n;
  streamIndex=n?options[n-1]:selected.number-1;
  var stream=stations[streamIndex], token=attempt;
  function failed(){
    if(token!==attempt||current!==selected)return;
    if(n<options.length){if(wasFull)full=true;playStream(n+1);}
    else {stopAttempt();statusText(23);}
  }
  statusText(24);
  try{
    if(mag){
      if(mag.Play("ffmpeg "+stream[3])===false){failed();return;}
      statusText(25);
    }else{
      a.onerror=failed;
      a.onplaying=function(){
        if(token!==attempt)return;
        clearTimeout(waiting);statusText(22);
        if(wasFull)showPlayer();
      };
      a.src=stream[3];
      if(n<options.length)waiting=setTimeout(failed,14000);
      var promise=a.play();
      if(promise&&promise.catch)promise.catch(function(e){
        if(token!==attempt)return;
        if(e.name==="NotAllowedError"){stopAttempt();statusText(26);}
        else failed();
      });
    }
    if(token!==attempt)return;
    try{pollTrack();}catch(ignore){}
    if(wasFull&&mag)showPlayer();
  }catch(err){failed();}
}
