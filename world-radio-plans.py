"""Stalker 4.9.35. Run from a private directory as root: check / apply / rollback."""
import os,sys,hashlib,tempfile,subprocess,secrets,fcntl
from pathlib import Path
target=Path('/var/www/miptv.in.ua/stalker_portal/server/lib/stb.class.php')
state=Path('/root/world-radio-plans')
expected='ed9646f677ec020acb848d54e28c649aa4edbe4e14878ccb7860d720147e27c0'
anchor=b"        // change order order according to the package"
result=b"        $result = array(\n            'all_modules'        => $all_modules,"
block=b"""        // World Radio is available with or without a tariff plan.
        $wrModule = 'external_world-radio';
        $all_modules = array_values(array_diff($all_modules, array($wrModule)));
        if ($wrInstalled) {
            $wrAt = array_search('tv', $all_modules, true);
            array_splice($all_modules, $wrAt === false ? count($all_modules) : $wrAt, 0, array($wrModule));
        }

"""
def patch(base):
    if hashlib.sha256(base).hexdigest()!=expected or base.count(anchor)!=1 or base.count(result)!=1:
        raise SystemExit('Unexpected stb.class.php. No changes.')
    return base.replace(anchor,b"        $wrInstalled = in_array('external_world-radio', $installed_apps, true);\n\n"+anchor).replace(result,block+result)
def mysql(sql):
    if not sys.stdin.isatty():
        raise SystemExit('Run from an interactive SSH terminal to enter the MySQL password.')
    proc=subprocess.run(['mysql','--batch','--skip-column-names','-u','root','-p','stalker_db','-e',sql],stdout=subprocess.PIPE)
    if proc.returncode:
        raise SystemExit('MySQL failed. PHP unchanged. Check the error above and run check before retrying.')
    return proc.stdout.decode().strip()
covered="""SELECT DISTINCT pp.plan_id FROM package_in_plan pp
JOIN services_package sp ON sp.id=pp.package_id
JOIN service_in_package si ON si.package_id=sp.id
WHERE pp.optional=0 AND sp.type='module' AND si.service_id='external_world-radio'"""
audit="""SELECT t.id,t.name,IF(c.plan_id IS NULL,'MISSING','OK') FROM tariff_plan t
LEFT JOIN ("""+covered+""") c ON c.plan_id=t.id ORDER BY t.id;
SELECT COUNT(*) FROM tariff_plan t LEFT JOIN ("""+covered+""") c ON c.plan_id=t.id WHERE c.plan_id IS NULL;"""
def run(mode):
    if mode not in ('check','apply','rollback'):raise SystemExit('check | apply | rollback')
    os.umask(0o077)
    state.mkdir(exist_ok=True,mode=0o700)
    lock=open(state/'lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    backup=state/'stb.original'
    token=state/'package'
    if target.is_symlink() or not target.is_file():raise SystemExit('Unexpected target')
    cur=target.read_bytes()
    base=backup.read_bytes() if backup.exists() else cur
    new=patch(base)
    if cur not in (base,new):raise SystemExit('File changed. No changes.')
    if mode=='rollback' and not (backup.exists() and token.exists()):raise SystemExit('No saved installation')
    desired=base if mode=='rollback' else new
    stat=target.stat()
    with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.php',delete=False) as f:
        path=Path(f.name);f.write(desired)
    try:
        subprocess.run(['php','-l',str(path)],check=True)
        if mode=='check':
            print(mysql("SELECT alias,current_version,status FROM apps WHERE alias='world-radio';"+audit))
            print('Last number = plans without mandatory World Radio. No changes.');return
        if not backup.exists():backup.write_bytes(base)
        if not token.exists():token.write_text(secrets.token_hex(12))
        ident='wr_auto_'+bytes.fromhex(token.read_text()).hex()
        if mode=='apply':
            sql=f"""
SET @ready=(SELECT COUNT(*)=1 FROM apps WHERE alias='world-radio' AND status=1 AND current_version<>'');
INSERT INTO services_package(external_id,name,description,type,all_services,service_type,price)
SELECT '{ident}','World Radio','World Radio automatic package','module',0,'periodic',0 FROM DUAL
WHERE @ready AND NOT EXISTS(SELECT 1 FROM services_package WHERE external_id='{ident}')
AND EXISTS(SELECT 1 FROM tariff_plan WHERE id NOT IN ({covered}));
SET @p=(SELECT id FROM services_package WHERE external_id='{ident}' AND type='module' AND all_services=0 AND price=0);
INSERT INTO service_in_package(service_id,package_id,type,options)
SELECT 'external_world-radio',@p,'module','' FROM DUAL WHERE @ready AND @p IS NOT NULL
AND NOT EXISTS(SELECT 1 FROM service_in_package WHERE package_id=@p);
INSERT INTO package_in_plan(package_id,plan_id,optional)
SELECT @p,t.id,0 FROM tariff_plan t LEFT JOIN ({covered}) c ON c.plan_id=t.id
WHERE @ready AND @p IS NOT NULL AND c.plan_id IS NULL
AND NOT EXISTS(SELECT 1 FROM service_in_package WHERE package_id=@p AND service_id<>'external_world-radio');
{audit}
SELECT @ready;
"""
        else:
            sql=f"""
SET @p=(SELECT id FROM services_package WHERE external_id='{ident}' AND type='module' AND price=0);
SET @safe=NOT EXISTS(SELECT 1 FROM service_in_package WHERE package_id=@p AND service_id<>'external_world-radio');
DELETE FROM package_in_plan WHERE package_id=@p AND optional=0 AND @safe;
DELETE FROM service_in_package WHERE package_id=@p AND service_id='external_world-radio' AND @safe
AND NOT EXISTS(SELECT 1 FROM package_in_plan WHERE package_id=@p);
DELETE FROM services_package WHERE id=@p AND external_id='{ident}' AND @safe
AND NOT EXISTS(SELECT 1 FROM package_in_plan WHERE package_id=@p);
SELECT COUNT(*) FROM services_package WHERE external_id='{ident}';
"""
        out=mysql(sql)
        print(out)
        if not out.endswith('\n0\n1') and mode=='apply':raise SystemExit('Check application and plans. PHP unchanged. Use rollback if needed.')
        if mode=='rollback' and out!='0':raise SystemExit('Package changed, inspect manually.')
        if cur!=target.read_bytes():raise SystemExit('Concurrent change. Check package and file.')
        if cur!=desired:
            os.chown(path,stat.st_uid,stat.st_gid)
            os.chmod(path,stat.st_mode&0o777)
            os.replace(path,target)
        print(mode+' OK')
    finally:
        if path.exists():path.unlink()
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)==2 else 'check')
