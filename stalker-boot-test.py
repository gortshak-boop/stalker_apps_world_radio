"""Read Nginx combined logs or test tile omission or one-hour EPG for one Stalker user."""
import argparse, hashlib, ipaddress, os, re, subprocess, tempfile, gzip
from pathlib import Path
from urllib.parse import parse_qs

target = Path('/var/www/miptv.in.ua/stalker_portal/server/lib/stb.class.php')
backup = Path('/root/world-radio-plans/boot-test.original')
expected = '071bac3ac60c6a8715356f718bea9a79843e41efd8e39206a93509776796f5a6'

def trace(ip, files):
    addr = str(ipaddress.ip_address(ip)).encode()+b' '
    for filename in files:
        with (gzip.open if filename.endswith('.gz') else open)(filename,'rb') as log:
            for line in log:
                if not line.startswith(addr):
                    continue
                fields = line.split(None,10)
                if len(fields)<10:
                    continue
                path,_,query = fields[6].decode('ascii','ignore').partition('?')
                if path not in ('/stalker_portal/server/load.php','/stalker_portal/server/api/ext_module.php','/stalker_portal/c/','/stalker_portal/c/index.html','/stalker_portal/c/tv.js','/stalker_portal/c/tv_archive.js','/stalker_portal/c/main_menu.js'):
                    continue
                args = parse_qs(query)
                def safe(key):
                    value = args.get(key,['-'])[0]
                    return value if re.fullmatch('[a-zA-Z0-9_.-]{1,48}',value) else '-'
                print(fields[3].decode('ascii','ignore'),path.split('/')[-1] or 'portal',safe('type'),safe('action'),safe('period') if safe('period').isdigit() else '-',safe('name') if path.endswith('ext_module.php') else '-',fields[8].decode(),fields[9].decode())

def change(mode,uid):
    if not 0 < uid < 2147483648 or target.is_symlink():
        raise SystemExit('Invalid ID or path')
    old = target.read_bytes()
    base = backup.read_bytes() if backup.exists() else old
    if hashlib.sha256(base).hexdigest()!=expected:
        raise SystemExit('Unknown stb.class.php. No changes.')
    marker = b'if ($wrInstalled) {'
    if base.count(marker)!=1:
        raise SystemExit('Unexpected marker')
    test = base.replace(marker, ('if ($wrInstalled && (int) $this->id !== %d) {' % uid).encode())
    epg_line = b"        $profile['epg_data_block_period_for_stb'] = Config::getSafe('epg_data_block_period_for_stb', 5);"
    if base.count(epg_line)!=1:
        raise SystemExit('Unexpected EPG setting')
    short = base.replace(epg_line,epg_line + ("\n        if ((int) $this->id === %d) { $profile['epg_data_block_period_for_stb'] = 1; }" % uid).encode())
    if old not in (base,test,short):
        raise SystemExit('File changed or other test ID. No changes.')
    if mode=='check':
        print('Tile omitted' if old==test else 'EPG 1h' if old==short else 'Ready')
        return
    desired = test if mode=='omit' else short if mode=='epg1' else base
    if old==desired:
        print('Already in requested state')
        return
    backup.parent.mkdir(mode=0o700,exist_ok=True)
    if not backup.exists():
        with backup.open('xb') as f:
            f.write(base)
    st=target.stat()
    with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.php',delete=False) as f:
        tmp=Path(f.name)
        f.write(desired)
    try:
        subprocess.run(['php','-l',str(tmp)],check=True)
        os.chown(tmp,st.st_uid,st.st_gid)
        os.chmod(tmp,st.st_mode & 0o777)
        if target.read_bytes()!=old or backup.read_bytes()!=base:
            raise SystemExit('File changed')
        os.replace(tmp,target)
        print(mode,'OK')
    finally:
        if tmp.exists():
            tmp.unlink()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['trace','check','omit','epg1','restore'])
    p.add_argument('ip_or_uid')
    p.add_argument('logs',nargs='*')
    a=p.parse_args()
    if a.mode=='trace':
        trace(a.ip_or_uid,a.logs or ['/var/log/nginx/miptv.in.ua.log'])
    else:
        change(a.mode,int(a.ip_or_uid))
