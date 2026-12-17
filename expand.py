"""python expand.py full.json radio-playlists/countries (requires Babel)"""
from pathlib import Path
from babel import Locale
import sys,json,re,ipaddress,urllib.parse
base=json.loads(Path('stations.js').read_text()[13:].strip(' ;\n'))
rows=base[:]
seen={s[3] for s in rows}
def add(name,cc,url,tags='',codec=''):
    if cc=='RU' or not re.fullmatch('[A-Z]{2}',cc) or not name or url in seen:return
    if not re.fullmatch(r"https?://[a-zA-Z0-9.-]+(:[0-9]+)?(/[a-zA-Z0-9._~%/?&=:+,@!-]*)?",url) or len(url)>350:return
    if re.search(r'\.(m3u8?|pls|asx)(\?|$)',url,re.I):return
    u=urllib.parse.urlsplit(url)
    h=u.hostname
    if not re.fullmatch(r'([a-z0-9-]+\.)+[a-z]{2,24}',h) or h.endswith(('.ru','.su','.local','.internal','.localhost')):return
    try:
        if u.port is not None and not (u.port in (80,443) or u.port>=1024):return
    except ValueError:return
    seen.add(url)
    rows.append([' '.join(name.split())[:75],cc,tags.lower()[:65],url,[],codec])
for s in json.load(open(sys.argv[1])):
    if s['lastcheckok'] and not s['hls'] and s['codec'] in ('MP3','AAC','AAC+'):
        add(s['name'].strip(),s['countrycode'],s['url_resolved'] or s['url'],s['tags'],s['codec'])
print('Radio Browser additions',len(rows)-len(base))
n=len(rows)
for p in sorted(Path(sys.argv[2]).glob('??.m3u')):
    name=''
    for line in p.read_text().splitlines():
        if line.startswith('#EXTINF:'):name=line.partition('",')[2]
        elif line.startswith('http') and name:add(name,p.stem.upper(),line.strip())
print('Playlist additions',len(rows)-n)
codes=sorted(set(s[1] for s in rows))
print(len(rows),len(codes),sum(s[1]=='UA' for s in rows))
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace(chr(8232),' ').replace(chr(8233),' ')
labels={l:{c:Locale.parse(l).territories.get(c,c) for c in codes} for l in ['uk','en','ru']}
flags=[p.stem.upper() for p in Path('img/flags').glob('*.png')]
Path('extra.js').write_text('var territories='+dump(labels)+', flags='+dump(flags)+';\nstations=stations.concat(JSON.parse('+dump(dump(rows[len(base):]))+'));\n')
Path('streams').mkdir(exist_ok=True)
for i in range(0,len(rows),500):
    Path('streams/%d.json'%(i//500)).write_text(dump([s[3] for s in rows[i:i+500]]))
