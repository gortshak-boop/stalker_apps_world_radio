"""World Radio 0.10.0, Python 3.8+. Run outside the web root with the app directory as argument."""
import collections,fcntl,io,json,os,re,sys,tempfile,urllib.request,zipfile
from pathlib import Path
from urllib.parse import urlsplit
root=Path(sys.argv[1]).resolve()
os.chdir(root)
lock=os.open('.',os.O_RDONLY)
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert json.loads(Path('package.json').read_text())['version']=='0.10.0'
def dump(v):
    return json.dumps(v,ensure_ascii=False,separators=(',',':')).replace(chr(8232),' ').replace(chr(8233),' ')
def download(url):
    req=urllib.request.Request(url,headers={'User-Agent':'WorldRadio-Stalker/0.9'})
    with urllib.request.urlopen(req,timeout=120) as response:
        data=response.read(160000001)
    if len(data)>160000000:raise ValueError('Oversized download')
    return data
def write(p,text):
    dest=Path(p)
    if dest.exists() and dest.read_text()==text:return
    with tempfile.NamedTemporaryFile(mode='w',dir=dest.parent,delete=False,encoding='utf8') as f:
        f.write(text)
    os.chmod(f.name,0o644)
    os.replace(f.name,dest)
if len(sys.argv)==4:
    data=json.loads(Path(sys.argv[2]).read_bytes())
    playlists={p.stem.upper():p.read_text() for p in Path(sys.argv[3]).glob('??.m3u')}
else:
    data=json.loads(download('https://de1.api.radio-browser.info/json/stations/search?hidebroken=true&order=clickcount&reverse=true&limit=100000'))
    with zipfile.ZipFile(io.BytesIO(download('https://codeload.github.com/AlonDrilich/radio-playlists/zip/refs/heads/main'))) as z:
        playlists={Path(p.filename).stem.upper():z.read(p).decode('utf8') for p in z.infolist() if re.search('/countries/[a-z]{2}[.]m3u$',p.filename) and p.file_size<10000000}
if len(data)<40000 or len(playlists)<100:raise ValueError('Incomplete sources')
text=Path('extra.js').read_text()
header=text.split('\nstations=')[0]
countries=json.loads(header.split('=',1)[1].split(', flags=')[0])['uk']
rows=json.loads(Path('stations.js').read_text()[13:].strip(' ;\n'))
base=len(rows)
rows+=json.loads(json.loads(text.split('concat(JSON.parse(',1)[1].split('));\n',1)[0]))
before=len(rows)
lookup={s[3]:i for i,s in enumerate(rows)}
local=json.loads(Path('logos.js').read_text().split('=',1)[1].strip(' ;\n'))
logos=[]
for i in range((before+499)//500):logos.extend(json.loads(Path('sources/%d.json'%i).read_text()))
logos=logos[:before]
if len(logos)!=before or before<55349:raise ValueError('Invalid installed data')
def valid(u,icon=False):
    if not isinstance(u,str) or not re.fullmatch(r'https?://[A-Za-z0-9.-]+[.][a-zA-Z]{2,24}(:[0-9]+)?(/[a-zA-Z0-9._~%/?&=:+,@!-]*)?',u) or len(u)>350:return False
    x=urlsplit(u)
    try:port=x.port
    except ValueError:return False
    if x.hostname.endswith(('.ru','.su','.localhost','.local','.internal')):return False
    if icon:return not port and re.fullmatch(r'https://[a-zA-Z0-9.-]+/[A-Za-z0-9_./?&=+%-]+',u) and not re.search('twitter|facebook|designer_favicon|youtube|google.com|[.]svg',u,re.I)
    return (port is None or port in (80,443) or port>=1024) and not re.search(r'[.](m3u8?|pls|asx)([?]|$)',u,re.I)
live={};top=[];groups=collections.defaultdict(list)
def add(cc,u,name,icon,r=None):
    if not cc or cc=='RU' or cc not in countries or not valid(u):return
    name=' '.join(name.split())[:75]
    if not name:return
    if u not in lookup:
        if len(rows)>=99999:return
        lookup[u]=len(rows);rows.append([name,cc,'',u,[],r['codec'] if r else '']);logos.append('')
    i=lookup[u]
    if rows[i][1]!=cc:return
    if r and i not in live:
        live[i]=max(0,min(2000,int(r.get('bitrate') or 0)))
        if len(top)<100:top.append(i)
        if i>=base and r.get('tags'):rows[i][2]=r['tags'].lower()[:105]
        site=r.get('homepage') or ''
        if valid(site):groups[cc,rows[i][0].casefold(),urlsplit(site).hostname].append(i)
    if icon and u not in local:
        icon=icon.replace('http://','https://',1)
        if valid(icon,True) and (r or not logos[i]):logos[i]=icon
for r in data:
    if r.get('lastcheckok') and not r.get('hls') and r.get('codec') in ('MP3','AAC','AAC+'):
        add(r['countrycode'],r['url_resolved'] or r['url'],r['name'],r.get('favicon'),r)
if len(live)<40000:raise ValueError('Too few checked streams')
for cc,body in sorted(playlists.items()):
    name=icon=''
    for line in body.splitlines():
        if line.startswith('#EXTINF:'):
            name=line.partition('",')[2];m=re.search('tvg-logo="([^"]+)"',line);icon=m and m[1]
        elif line.startswith('http') and name:add(cc,line.strip(),name,icon);name=''
backup={}
for key,group in groups.items():
    if len(key[1])<4:continue
    for i in group:
        others=[j for j in group if rows[j][3].split('://')[1]!=rows[i][3].split('://')[1]]
        if others:backup[i]=sorted(others,key=lambda j:-live[j])[:4]
# id / localized titles / tag and name patterns
rules="""top;Популярне;Top 100;Популярное;-
pop;Поп;Pop;Поп;pop|top 40|поп
rock;Рок;Rock;Рок;rock|рок
ua-rock;Український рок;Ukrainian rock;Украинский рок;rock|roks|рок
80s;Диско 80-х;80s Disco;Диско 80-х;80s|80's|1980s|80-х|eighties
90s;Хіти 90-х;90s Hits;Хиты 90-х;90s|90's|1990s|90-х|nineties
00s;Нульові;2000s;Нулевые;2000s|2000|00s|00's|нулевые
70s;Ретро 70-х;70s Retro;Ретро 70-х;70s|70's|1970s|70-х|seventies
dance;Dance / Club;Dance / Club;Dance / Club;dance|club|edm|eurodance
house;House / Deep House;House / Deep House;House / Deep House;house|deephouse
techno;Techno / Trance;Techno / Trance;Techno / Trance;techno|trance|psytrance
dnb;Drum & Bass;Drum & Bass;Drum & Bass;drum *(?:and|&|n) *bass|dnb|jungle
synth;Synthwave / Retro;Synthwave / Retro;Synthwave / Retro;synthwave|retrowave|synthpop|synth wave
electro;Електроніка;Electronic;Электроника;electronic|electro|electronica|edm
rap;Хіп-хоп / Реп;Hip-Hop / Rap;Хип-хоп / Рэп;hip[ -]?hop|rap|рэп
soul;R&B / Soul;R&B / Soul;R&B / Soul;r&b|rnb|soul|rhythm and blues
chanson;Шансон / Авторська;Chanson;Шансон / Авторская;chanson|шансон|бард|авторская
jazz;Джаз;Jazz;Джаз;jazz|джаз
blues;Блюз;Blues;Блюз;blues|блюз
classical;Класика;Classical;Классика;classical|symphony|opera|классика
chill;Chillout / Lounge;Chillout / Lounge;Chillout / Lounge;chill(?:[ -]?out)?|lounge|relax
lofi;Lo-Fi;Lo-Fi;Lo-Fi;lo[ -]?fi
ambient;Ембієнт;Ambient;Эмбиент;ambient|soundscape
metal;Metal / Hard Rock;Metal / Hard Rock;Metal / Hard Rock;metal|hard rock|hardrock
indie;Indie / Alternative;Indie / Alternative;Indie / Alternative;indie|alternative
latin;Латино;Latin;Латино;latin|latina|latino|salsa|bachata|reggaeton
reggae;Регі;Reggae;Регги;reggae|dub|dancehall
scores;Саундтреки;Soundtracks;Саундтреки;soundtracks?|movie|film music|ost|cinema
disco;Диско;Disco;Диско;disco|italodisco
trance;Транс;Trance;Транс;trance|psytrance
country;Кантрі;Country;Кантри;country|bluegrass
funk;Funk & Soul;Funk & Soul;Funk & Soul;funk|soul
oldies;Ретро;Oldies;Ретро;oldies|retro|ретро
folk;Фолк / Народна;Folk;Фолк / Народная;folk|folklore|traditional|народна
kpop;K-Pop / J-Pop;K-Pop / J-Pop;K-Pop / J-Pop;[kj][ -]?pop|korean pop
kids;Для дітей;Kids;Детское;kids|children|детское|дитяче|kinder
sport;Спорт;Sports;Спорт;sports?|football|спорт
xmas;Різдвяні;Christmas;Новогоднее;christmas|xmas|weihnachten|рождество
comedy;Гумор;Comedy;Юмор;humor|comedy|humour|юмор
news;Новини / Розмовні;News / Talk;Новости / Разговоры;news|talk|новини|новости
hits;Хіти;Hits;Хиты;hits|top40|top 40|charts|хіти""".splitlines()
names=[];indices={}
tags=[' '+s[2].lower()+' '+s[0].lower() for s in rows]
for line in rules:
    code,uk,en,ru,pattern=line.split(';')
    regex=re.compile(r'(?<!\w)(?:'+pattern+r')(?!\w)')
    ids=top if code=='top' else [i for i,t in enumerate(tags) if (code!='ua-rock' or rows[i][1]=='UA') and regex.search(t)]
    if not ids:raise ValueError(code)
    names.append([code,uk,en,ru]);indices[code]=ids
n=len(rows)
bundle=header+'\nstations=stations.concat(JSON.parse('+dump(dump(rows[base:]))+'));\n'
bundle+='var backups='+dump(backup)+',bitrates='+dump([live.get(i,0) for i in range(n)])+',checked="'+''.join('1' if i in live else '0' for i in range(n))+'",remoteLogos="'+''.join(str(int(bool(u))) for u in logos)+'";\n'
bundle+='var genreList='+dump(names)+',genreIndex='+dump(indices)+';\n'
for i in range(0,n,500):
    write('streams/%d.json'%(i//500),dump([s[3] for s in rows[i:i+500]]))
    write('sources/%d.json'%(i//500),dump(logos[i:i+500]))
write('extra.js',bundle)
print('Stations',n,'added',n-before,'checked',len(live),'backups',len(backup),'genres',len(names),'UA rock',len(indices['ua-rock']),'UA',sum(s[1]=='UA' for s in rows))
