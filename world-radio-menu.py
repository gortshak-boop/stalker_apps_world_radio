"""Stalker 4.9.35. Run from /root, outside the web root."""
import hashlib, os, subprocess, sys, tempfile
from pathlib import Path

portal = Path('/var/www/miptv.in.ua/stalker_portal')
target = portal / 'server/api/ext_module.php'
backup = Path('/root/ext_module.world-radio.original')
original = 'cb34634dd0b5e653b3b7fb0defdd90a0c2537e245b1a28b343ef0371b0f6fcca'
marker = b"$app = $apps->getAppInfo($app['id']);"
branch = b"""if ($alias === 'world-radio' && $app['alias'] === 'world-radio') {
    $version = $app['current_version'];
    if (!preg_match('/^[0-9]+[.][0-9]+[.][0-9]+$/D', $version)) {
        echo 'loader.next();';
        exit;
    }
    $relative = 'stalker_apps/world-radio/'.$version;
    if (!is_readable(dirname(dirname(dirname(__DIR__))).'/'.$relative.'/index.html')) {
        echo 'loader.next();';
        exit;
    }
    header('Content-Type: application/javascript; charset=UTF-8');
    header('Cache-Control: no-store');
    ?>
(function () {
    var url = location.protocol + '//' + location.host + '/<?= $relative ?>/';
    main_menu.add('World Radio', [], url + 'img/{0}/icons/2010.png', function () {
        stb.setFrontPanel('.');
        var params = stb.add_referrer('?', this.module.layer_name);
        window.location = url + 'index.html' + params;
    }, {layer_name: 'external_world-radio'});
    loader.next();
})();
<?php
    exit;
}
"""
def require(ok, msg):
    if not ok: raise SystemExit(msg)
def digest(data): return hashlib.sha256(data).hexdigest()
def run(mode):
    require(mode in ('check','apply','rollback'), 'check | apply | rollback')
    require(not target.is_symlink() and target.is_file(), 'Unexpected target')
    current = target.read_bytes()
    base = backup.read_bytes() if backup.exists() else current
    require(digest(base)==original and base.count(marker)==1, 'Unexpected source or backup. No changes.')
    patched = base.replace(marker, branch+marker)
    require(current in (base,patched), 'Portal file changed. No changes.')
    if mode=='rollback':
        require(backup.exists() and current==patched, 'No matching patch')
        new = base
    else:
        app = portal.parent / 'stalker_apps/world-radio/0.2.0'
        for f in ['index.html','stations.js','radio.js']+['img/%s/icons/2010.png'%h for h in (480,576,720,1080)]:
            require((app/f).is_file(), 'Missing '+f)
        if current==patched: print('Already applied'); return
        new = patched
    stat = target.stat()
    with tempfile.NamedTemporaryFile(dir='/root' if mode=='check' else target.parent,delete=False) as tmp:
        tmp.write(new)
    path = Path(tmp.name)
    try:
        subprocess.run(['php','-l',str(path)],check=True)
        if mode=='check': print('OK. No portal changes.'); return
        if not backup.exists():
            with backup.open('xb') as out: out.write(base)
        require(backup.read_bytes()==base and target.read_bytes()==current,'Concurrent change')
        os.chown(path,stat.st_uid,stat.st_gid)
        os.chmod(path,stat.st_mode & 0o777)
        os.replace(path,target)
        print(mode+' OK')
    finally:
        if path.exists(): path.unlink()
if __name__=='__main__': run(sys.argv[1] if len(sys.argv)==2 else 'check')
