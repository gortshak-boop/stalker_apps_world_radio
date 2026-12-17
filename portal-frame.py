"""Stalker 4.9.35. Run from /root, outside the web root."""
import hashlib, os, subprocess, sys, tempfile
from pathlib import Path

portal = Path('/var/www/miptv.in.ua/stalker_portal')
target = portal / 'server/api/ext_module.php'
backup = Path('/root/ext_module.world-radio.before-frame')
original = 'bfaa8faad18d3f2ff5dddeb5f2aef59a6966e5cdd84be0ce34af82c1bcf2cbeb'
marker = b"""        window.location = url + 'index.html' + params;"""
branch = rb"""        var src=url+'index.html'+params;
        if(!/\/(0\.[0-6]\.[0-9]+)\//.test(url)){
            if(document.getElementById('worldRadioFrame'))return;
            var frame=document.createElement('iframe');
            frame.id='worldRadioFrame';
            frame.style.cssText='position:fixed;left:0;top:0;width:100%;height:100%;border:0;z-index:2147483646;background:#07141d';
            frame.src=src;
            var timer;
            window.worldRadioClose=function(win){
                if(!frame || win!==frame.contentWindow)return false;
                clearTimeout(timer);
                frame.parentNode.removeChild(frame);
                frame=null;
                window.worldRadioClose=null;
                window.focus();
                main_menu.show();
                return true;
            };
            frame.onload=function(){
                if(!frame)return;
                if(!frame.contentWindow.closeRadio){window.worldRadioClose(frame.contentWindow);return;}
                clearTimeout(timer);
                frame.contentWindow.focus();
            };
            main_menu.hide();
            timer=setTimeout(function(){if(frame)window.worldRadioClose(frame.contentWindow);},30000);
            document.body.appendChild(frame);
            frame.focus();
        }else window.location=src;"""
def require(ok, msg):
    if not ok: raise SystemExit(msg)
def digest(data): return hashlib.sha256(data).hexdigest()
def run(mode):
    require(mode in ('check','apply','rollback'), 'check | apply | rollback')
    require(not target.is_symlink() and target.is_file(), 'Unexpected target')
    current = target.read_bytes()
    base = backup.read_bytes() if backup.exists() else current
    require(digest(base)==original and base.count(marker)==1, 'Unexpected source or backup. No changes.')
    patched = base.replace(marker, branch)
    require(current in (base,patched), 'Portal file changed. No changes.')
    if mode=='rollback':
        require(backup.exists() and current==patched, 'No matching patch')
        new = base
    else:
        app = portal.parent / 'stalker_apps/world-radio/0.10.0'
        for f in ['index.html','stations.js','radio.js','remote.js']+['img/%s/icons/2010.png'%h for h in (480,576,720,1080)]:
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
