<?php
// Keep using the installed 0.9 data set while its existing cron job maintains it.
header('Content-Type: application/javascript; charset=UTF-8');
header('Cache-Control: no-store');
$old=dirname(__DIR__).'/0.9.0/';
if(is_readable($old.'extra.js') && is_readable($old.'streams/0.json') &&
   is_readable($old.'sources/0.json') && is_readable($old.'logo.php') && is_readable($old.'now.php')){
    echo 'catalogBase="../0.9.0/";';
}
