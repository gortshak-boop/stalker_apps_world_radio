import json,pathlib,sys,urllib.request
stations={}
def add(s,mood=None):
    if mood == "ru" or s["countrycode"].upper() in ("RU","RUS"):return
    u=s.get('url_resolved') or s['url']
    from urllib.parse import urlsplit
    if (urlsplit(u).hostname or '').rstrip('.').lower().endswith(('.ru','.su','.рф','.xn--p1ai')):return
    if not u.startswith(('https://','http://')) or s.get('hls') or '.m3u8' in u or any(c.isspace() for c in u):return
    row=stations.setdefault(u,[s['name'].strip(),s['countrycode'],s['tags'][:90],u,[],s['codec']])
    if mood: row[4].append(mood)
def read(file,url):
    if len(sys.argv)>1:return json.loads(pathlib.Path(sys.argv[1],file).read_text())
    return json.load(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'WorldRadioStalker/0.1'}),timeout=20))
for code in 'UA PL DE FR GB US CA IT ES NL AT CZ JP BR TR AU SE CH RO SK LT GR IN'.split():
    for s in read(code,'https://de1.api.radio-browser.info/json/stations/search?countrycode='+code+'&limit=50&hidebroken=true&order=clickcount&reverse=true'):add(s)
for group in read('catalog.json','https://tenyls.github.io/slynet-radio/catalog.json')['curated']:
    for s in group['stations']:add(s,group['id'])
print(len(stations))
pathlib.Path('stations.js').write_text('var stations='+json.dumps(list(stations.values()),ensure_ascii=True,indent=1)+';\n')
