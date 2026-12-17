function device(){
  try{return window.gSTB || (parent!==window && parent.gSTB);}catch(e){return window.gSTB;}
}
function closeRadio(){
  try{return parent!==window && parent.worldRadioClose && parent.worldRadioClose(window);}catch(e){return false;}
}
var digitAt=0;
function remoteCode(e){
  var code=e.keyCode||e.which||e.charCode||0, key=e.key||"";
  if(/^[0-9]$/.test(key))return key.charCodeAt(0);
  if(/^(Digit|Numpad)[0-9]$/.test(e.code||""))return e.code.charCodeAt(e.code.length-1);
  if(code>=96&&code<=105)return code-48;
  if(code>=403&&code<=406)return code;
  if(key==="Enter"||key==="OK"||code===29443)return 13;
  if(key==="Exit"||key==="GoBack"||code===10182)return 27;
  return code;
}
document.onkeypress=function(e){
  var k=remoteCode(e);
  if(k>=48&&k<=57&&!typing&&Date.now()-digitAt>120){
    if(full)hidePlayer();
    if(!sleeping)inputKey(e,k);
    e.preventDefault();
  }
};
function storageWarning(k){
  if(k!=="fav"||digits)return;
  el("number").textContent={uk:"Обране лише на цей сеанс",ru:"Избранное только на этот сеанс",en:"Favorites for this session only"}[language];
  clearTimeout(numberTimer);
  numberTimer=setTimeout(function(){if(!digits)el("number").textContent="";},2200);
}
