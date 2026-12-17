"""Set TV as default focus for the matching Stalker menu build."""
import hashlib, os, sys, tempfile
from pathlib import Path

target = Path('/var/www/miptv.in.ua/stalker_portal/c/main_menu.js')
backup = Path('/root/world-radio-plans/main_menu.original.js')
digest = 'ad151fe7ebc6f949660071f4ef7324933bf6c7304d6c39ca2117e14fac23cfea'
prefix = b'        this.map = sorted_map;\n\n'
anchor = b'        this.set_focused_module();'
patch = b"""        // Keep the carousel order and respect explicit deep links.
        if (!focus_module && this.map.length > 1) {
            for (var pos = 0; pos < this.map.length; pos++) {
                var tile = this.map[pos];
                if (tile && tile.module && tile.module.layer_name === 'tv') {
                    var offset = (pos + this.map.length - 1) % this.map.length;
                    this.map = this.map.slice(offset).concat(this.map.slice(0, offset));
                    break;
                }
            }
        }
""" + anchor

def run(mode):
    if mode not in ('apply','rollback','check') or target.is_symlink():
        sys.exit('Check mode or target')
    cur = target.read_bytes()
    base = backup.read_bytes() if backup.exists() else cur
    if hashlib.sha256(base).hexdigest()!=digest or base.count(prefix+anchor)!=1:
        sys.exit('Unknown main_menu.js. No changes.')
    new = base.replace(prefix+anchor, prefix+patch)
    if cur not in (base,new):
        sys.exit('Menu changed. No changes.')
    desired = base if mode=='rollback' else new
    if mode=='check' or cur==desired:
        print('TV focus installed' if cur==new else 'Original menu')
        return
    backup.parent.mkdir(mode=0o700, exist_ok=True)
    if not backup.exists():
        with backup.open('xb') as f:
            f.write(base)
    st = target.stat()
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(desired)
    try:
        os.chown(tmp,st.st_uid,st.st_gid)
        os.chmod(tmp,st.st_mode & 0o777)
        if target.read_bytes()!=cur:
            sys.exit('Concurrent edit')
        os.replace(tmp,target)
        print(mode+' OK')
    finally:
        if tmp.exists():
            tmp.unlink()

if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)==2 else 'check')
