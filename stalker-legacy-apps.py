"""Stalker 4.9.35: restrict external tiles by model, preserving native modules."""
import argparse, fcntl, hashlib, os, re, subprocess, tempfile
from pathlib import Path

target = Path('/var/www/miptv.in.ua/stalker_portal/server/lib/stb.class.php')
state = Path('/root/stalker-legacy-apps')
digest = '071bac3ac60c6a8715356f718bea9a79843e41efd8e39206a93509776796f5a6'
anchor = b"        $result = array(\n            'all_modules'        => $all_modules,"
default = 'MAG200,MAG245,MAG245D,MAG250'
block = b"""        // Legacy STBs: filter after tariff ordering and application insertion.
        $legacyModel = isset($this->params['stb_type']) ? strtoupper(trim($this->params['stb_type'])) : '';
        if (in_array($legacyModel, array(MODELS), true)) {
            $all_modules = array_values(array_filter($all_modules, function ($module) {
                $name = strtolower(trim($module));
                if (strpos($name, 'external_') === 0) {
                    return $name === 'external_youtube';
                }
                return !in_array($name, array('world-radio', 'world_radio', 'worldradio', 'uakino', 'ua-kino', 'ua_kino'), true);
            }));
        }

"""

def build(base, names):
    if hashlib.sha256(base).hexdigest()!=digest or base.count(anchor)!=1:
        raise SystemExit('Unknown stb.class.php. Restore any active boot test first. No changes.')
    models=sorted(set(x.strip().upper() for x in names.split(',')))
    if not all(re.fullmatch('[A-Z0-9_-]{2,32}',m) for m in models):
        raise SystemExit('Invalid model list')
    print('Target models:', ', '.join(models))
    return base.replace(anchor,block.replace(b'MODELS',', '.join(map(repr,models)).encode())+anchor)

def write(path,data,live=False):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,suffix='.php' if live else '.tmp') as f:
        tmp=Path(f.name)
        f.write(data)
    try:
        if live:
            subprocess.run(['php','-l',str(tmp)],check=True)
            st=path.stat()
            os.chown(tmp,st.st_uid,st.st_gid)
            os.chmod(tmp,st.st_mode & 0o777)
            if path.read_bytes()!=live:
                raise SystemExit('Concurrent edit. Aborted.')
        os.replace(tmp,path)
    finally:
        if tmp.exists():
            tmp.unlink()

def run(mode,names=None):
    if mode not in ('apply','check','rollback') or target.is_symlink():
        raise SystemExit('Unexpected mode or target')
    state.mkdir(mode=0o700,exist_ok=True)
    with (state/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        original=state/'original'
        current=target.read_bytes()
        base=original.read_bytes() if original.exists() else current
        known=state/hashlib.sha256(current).hexdigest()
        if current!=base and not known.is_file():
            raise SystemExit('Unexpected live file. No changes.')
        if current!=base:
            line=next(x for x in current.splitlines() if b'in_array($legacyModel,' in x)
            print('Active:',line.decode().strip())
        else:
            print('Filter off')
        if not names and current!=base:
            desired=current
            if hashlib.sha256(base).hexdigest()!=digest:
                raise SystemExit('Invalid backup')
        else:
            desired=build(base,names or default)
        if mode=='check':
            print('Ready')
            return
        if mode=='rollback':
            desired=base
        if desired!=current:
            if not original.exists():
                write(original,base)
            if mode=='apply':
                write(state/hashlib.sha256(desired).hexdigest(),b'approved')
            write(target,desired,current)
        print(mode+' OK')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['check','apply','rollback'])
    parser.add_argument('--models',help='Replacement comma-separated model list')
    args=parser.parse_args()
    run(args.mode,args.models)
