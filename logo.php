<?php
// PHP 5.6. A numeric station ID selects a fixed HTTPS image from this release.
@ini_set('display_errors','0');
header('X-Content-Type-Options: nosniff');
header("Content-Security-Policy: default-src 'none'; sandbox");
function placeholder(){
    header('Content-Type: image/png');
    header('Cache-Control: public, max-age=1800');
    http_response_code(204);
    exit;
}
if(!isset($_GET['id']) || !is_string($_GET['id']) || !preg_match('/^[0-9]{1,5}$/D',$_GET['id'])){http_response_code(400);exit;}
$i=(int)$_GET['id'];
$path=__DIR__.'/sources/'.(int)floor($i/500).'.json';
if(!is_file($path)){http_response_code(404);exit;}
$items=json_decode(file_get_contents($path),true);
$url=isset($items[$i%500])?$items[$i%500]:'';
if(!function_exists('curl_init') || !preg_match('~^https://([a-z0-9.-]+\.[a-z]{2,})/[a-z0-9_./?&=+%-]+$~iD',$url,$m))placeholder();
$host=$m[1];
$key=sha1($url);
$dir=sys_get_temp_dir().'/wr08-icons-'.sha1(__DIR__);
if((!is_dir($dir)&&!@mkdir($dir,0700)&&!is_dir($dir))||is_link($dir)||(fileperms($dir)&0077)||(function_exists('posix_geteuid')&&fileowner($dir)!==posix_geteuid()))placeholder();
// At most 2048 slots. Serialize refreshes only for the same slot.
$f=fopen($dir.'/'.(hexdec(substr($key,0,4))%2048),'c+b');
if(!$f||!flock($f,LOCK_EX))placeholder();
$saved=stream_get_contents($f);
$data='';
if(substr($saved,0,40)===$key && time()-filemtime(stream_get_meta_data($f)['uri'])<(strlen($saved)>40?604800:3600)){
    $data=substr($saved,40);
}else{
    $ip=gethostbyname($host);
    if(!filter_var($ip,FILTER_VALIDATE_IP,FILTER_FLAG_IPV4|FILTER_FLAG_NO_PRIV_RANGE|FILTER_FLAG_NO_RES_RANGE) || preg_match('/^(0\.|100\.(6[4-9]|[789]\d|1[01]\d|12[0-7])\.|198\.1[89]\.|2(2[4-9]|3\d)\.)/',$ip))placeholder();
    $ch=curl_init($url);
    curl_setopt_array($ch,array(CURLOPT_RESOLVE=>array("$host:443:$ip"),CURLOPT_IPRESOLVE=>CURL_IPRESOLVE_V4,
        CURLOPT_FOLLOWLOCATION=>false,CURLOPT_CONNECTTIMEOUT=>2,CURLOPT_TIMEOUT=>4,CURLOPT_USERAGENT=>'WorldRadio/0.8',
        CURLOPT_WRITEFUNCTION=>function($ch,$chunk)use(&$data){
            if(strlen($data)+strlen($chunk)>262144)return 0;
            $data.=$chunk;return strlen($chunk);
        }));
    if(!curl_exec($ch)||curl_getinfo($ch,CURLINFO_HTTP_CODE)!=200)$data='';
    $info=$data?@getimagesizefromstring($data):false;
    if(!$info||!in_array($info[2],array(1,2,3,17),true)||$info[0]*$info[1]>2000000||min($info[0],$info[1])<24)$data='';
    ftruncate($f,0);rewind($f);fwrite($f,$key.$data);
}
fclose($f);
if(!$data)placeholder();
$info=@getimagesizefromstring($data);
if(!$info)placeholder();
header('Content-Type: '.$info['mime']);
header('Cache-Control: public, max-age=604800');
echo $data;
