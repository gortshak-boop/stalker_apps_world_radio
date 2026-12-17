<?php
// PHP 5.6+. Public endpoint accepts a catalog index only.
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
@ini_set('display_errors','0');
if (!isset($_GET['id']) || !is_string($_GET['id']) || !preg_match('/^[0-9]{1,5}$/D',$_GET['id']) || !function_exists('curl_init')) exit('{}');
$id=(int)$_GET['id'];
$list=json_decode(file_get_contents(__DIR__."/streams/".(int)floor($id/500).".json"),true);
if (!isset($list[$id%500])) exit("{}");
$url=$list[$id%500];
$dir=sys_get_temp_dir().'/wr50-'.sha1(__DIR__);
if ((!is_dir($dir) && !@mkdir($dir,0700)) || is_link($dir) || (fileperms($dir)&0077) || (function_exists('posix_geteuid') && fileowner($dir)!==posix_geteuid())) exit('{}');
$file=$dir.'/'.sha1($url).'.json';
$lock=fopen($file.'.lock','c');
if (isset($_GET['art'])) {
    $meta=is_file($file)?json_decode(file_get_contents($file),true):array();
    if(empty($meta['cover']) || !is_string($_GET['art']) || $_GET['art']!==sha1($meta['cover'])) {http_response_code(404);exit;}
    $jpg=$file.'.jpg';
    if (!flock($lock,LOCK_EX)) exit;
    if(!is_file($jpg) || @file_get_contents($jpg.'.key')!==$_GET['art']){
        $bytes=getData($meta['cover'],false,true);
        if(!is_string($bytes) || substr($bytes,0,3)!=="\xff\xd8\xff" || substr($bytes,-2)!=="\xff\xd9"){http_response_code(404);exit;}
        file_put_contents($jpg,$bytes);
        file_put_contents($jpg.'.key',$_GET['art']);
    }
    header('Content-Type: image/jpeg');
    header('Cache-Control: public,max-age=3600');
    header('X-Content-Type-Options: nosniff');
    readfile($jpg);exit;
}
if (!$lock || !flock($lock,LOCK_EX|LOCK_NB)) exit('{}');
if (is_file($file) && filemtime($file)>time()-24) exit(file_get_contents($file));
function getData($url,$icy=false,$image=false){
    $host=parse_url($url,PHP_URL_HOST);
    $port=parse_url($url,PHP_URL_PORT) ?: (strpos($url,'https:')===0?443:80);
    if (!preg_match('/^[a-z0-9.-]+$/iD',$host) || !in_array(parse_url($url,PHP_URL_SCHEME),array('http','https'))) return array();
    $ip=gethostbyname($host);
    if (!filter_var($ip,FILTER_VALIDATE_IP,FILTER_FLAG_IPV4|FILTER_FLAG_NO_PRIV_RANGE|FILTER_FLAG_NO_RES_RANGE) || preg_match('/^(100\.(6[4-9]|[789]\d|1[01]\d|12[0-7])\.|198\.1[89]\.|2(2[4-9]|3\d)\.)/',$ip)) return array();
    $c=curl_init($url);$data='';$step=0;$title='';
    curl_setopt_array($c,array(CURLOPT_RESOLVE=>array("$host:$port:$ip"),CURLOPT_IPRESOLVE=>CURL_IPRESOLVE_V4,
        CURLOPT_FOLLOWLOCATION=>false,CURLOPT_CONNECTTIMEOUT=>2,CURLOPT_TIMEOUT=>5,
        CURLOPT_USERAGENT=>'WorldRadio/0.6',CURLOPT_HTTPHEADER=>$icy?array('Icy-MetaData: 1'):array(),
        CURLOPT_HEADERFUNCTION=>function($ch,$line)use(&$step){
            if(preg_match('/^icy-metaint:\s*(\d+)/i',$line,$m)) $step=(int)$m[1];
            return strlen($line);
        },
        CURLOPT_WRITEFUNCTION=>function($ch,$block)use(&$data,&$title,&$step,$icy,$image){
            if(strlen($data)>($image?1048576:196608) || ($icy && (!$step || $step>131072))) return 0;
            $data.=$block;
            if($icy && strlen($data)>$step){
                $len=ord($data[$step])*16;
                if(strlen($data)>=$step+1+$len){
                    if(preg_match("/StreamTitle='(.*?)';/s",substr($data,$step+1,$len),$m)) $title=trim($m[1]);
                    return 0;
                }
            }
            return strlen($block);
        }));
    curl_exec($c);
    if(curl_getinfo($c,CURLINFO_HTTP_CODE)!=200) return array();
    if($image)return $data;
    if(!$icy) return json_decode($data,true);
    if(!preg_match('//u',$title)) return array();
    $parts=preg_split('/\s+[-–—]\s+/u',$title,2);
    return count($parts)==2?array('artist'=>$parts[0],'title'=>$parts[1]):array();
}
$path=basename(parse_url($url,PHP_URL_PATH));
$tavr=array('HitFM'=>'hit','HitFM_HD'=>'hit','KissFM'=>'kiss','KissFM_HD'=>'kiss','RadioROKS_HD'=>'roks','MelodiaFM'=>'melodia','RadioRelax'=>'relax');
$record=array();
if(strpos($url,'.radioparadise.com/')!==false){
    $mix=explode('-',$path);
    $ch=array('aac'=>0,'mellow'=>1,'rock'=>2,'global'=>3);
    if(isset($ch[$mix[0]])) $record=getData('https://api.radioparadise.com/api/now_playing?chan='.$ch[$mix[0]]);
}elseif(isset($tavr[$path])){
    $feed=getData('https://o.tavr.media/'.$tavr[$path]);
    if(!empty($feed[0]['song_id'])) $record=array('artist'=>$feed[0]['singer'],'title'=>$feed[0]['song']);
}else $record=getData($url,true);
$out=array();
if(!empty($record['artist']) && !empty($record['title']) && is_string($record['artist']) && is_string($record['title']) && strlen($record['artist'].$record['title'])<400){
    $out=array('artist'=>trim($record['artist']),'title'=>trim($record['title']));
    if(!empty($record['cover']) && strpos($record['cover'],'https://img.radioparadise.com/')===0) $out['cover']=$record['cover'];
    else{
        $art=getData('https://itunes.apple.com/search?entity=song&limit=4&term='.rawurlencode($out['artist'].' '.$out['title']));
        if(!empty($art['results'])) foreach($art['results'] as $item){
            if(!empty($item['artworkUrl100']) && strcasecmp($item['artistName'],$out['artist'])===0 && strcasecmp($item['trackName'],$out['title'])===0 && preg_match('~^https://[a-z0-9.-]+\.mzstatic\.com/~i',$item['artworkUrl100'])){
                $out['cover']=str_replace('100x100bb','500x500bb',$item['artworkUrl100']);break;
            }
        }
    }
}
if(isset($out['cover'])) $out['image']='now.php?id='.$id.'&art='.sha1($out['cover']);
$result=json_encode($out) ?: '{}';
file_put_contents($file,$result);
echo $result;
