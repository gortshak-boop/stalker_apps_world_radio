// Version-independent station URLs, partitioned by portal profile on this receiver.
var favoriteStore=(function(){
  function fingerprint(s){
    var h=5381,g=7;
    for(var i=0;i<s.length;i++){
      h=(h*33)^s.charCodeAt(i);
      g=(g*131+s.charCodeAt(i))|0;
    }
    return (h>>>0).toString(36)+"-"+(g>>>0).toString(36);
  }
  var profile="device";
  try{
    var portal=parent.stb||window.stb, p=portal&&portal.profile;
    var id=p&&(p.id||p.uid||p.login);
    if(id)profile=fingerprint(String(id));
  }catch(ignore){}
  var key="wr.fav."+profile, path=location.pathname.replace(/[^/]+\/[^/]*$/,"");
  if(!/^\/[a-zA-Z0-9_./-]*$/.test(path))path="/";
  function get(k){
    try{return localStorage.getItem(k);}catch(ignore){return null;}
  }
  function cookie(k){
    try{
      var parts=document.cookie.split(/;\s*/);
      for(var i=0;i<parts.length;i++)if(parts[i].indexOf(k+"=")===0)return parts[i].slice(k.length+1);
    }catch(ignore){}
    return null;
  }
  function put(k,v){
    try{
      document.cookie=k+"="+v+"; Path="+path+"; Max-Age=34560000; Expires="+new Date(Date.now()+34560000000).toUTCString()+"; SameSite=Lax";
      return cookie(k)===v;
    }catch(ignore){return false;}
  }
  function list(v){
    return Array.isArray(v)?v.filter(function(u){return typeof u==="string"&&/^https?:\/\//.test(u);}):[];
  }
  var missing=[],stamp=0;
  function write(urls){
    var t=stamp=Math.max(Date.now(),stamp+1),ok=false;
    try{localStorage.setItem(key,JSON.stringify({time:t,urls:urls,missing:missing}));ok=true;}catch(ignore){}
    var data=t+":"+urls.map(fingerprint).concat(missing).join(".");
    var backup=data.length<3500&&put(key,data);
    return ok||backup;
  }
  function load(){
    var record=null,c=cookie(key);
    try{record=JSON.parse(get(key));}catch(ignore){}
    if(record&&record.time&&(!c||record.time>=Number(c.split(":")[0]))){
      stamp=record.time;
      missing=record.missing||[];
      return list(record.urls);
    }
    if(c&&/^\d+:[a-z0-9.-]*$/.test(c)){
      var parts=c.split(":"),ids=parts[1]?parts[1].split("."):[],found={},result=[];
      stamp=Number(parts[0]);
      if(!ids.length)return [];
      ids.forEach(function(id){found[id]=null;});
      stations.forEach(function(s){var id=fingerprint(s[3]);if(found[id]===null)found[id]=s[3];});
      ids.forEach(function(id){if(found[id])result.push(found[id]);else missing.push(id);});
      return result;
    }
    var owner=get("wr.legacyOwner")||cookie("wr.legacyOwner"),legacy=[];
    if(!owner||owner===profile){
      try{legacy=list(JSON.parse(get("wr.fav")));}catch(ignore){}
      if(legacy.length&&write(legacy)){
        try{localStorage.setItem("wr.legacyOwner",profile);}catch(ignore){}
        put("wr.legacyOwner",profile);
      }
    }
    return legacy;
  }
  return {load:load,write:write};
})();
