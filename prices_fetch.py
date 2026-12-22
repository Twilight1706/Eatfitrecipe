"""Weekly price reader. You list product pages in sources.json; the bot reads the price from each page.
Check each shop's terms of use first and keep requests few (once a week). If a page changes, that line is skipped."""
import json,re,time,urllib.request,db,core
HDR={'User-Agent':'Mozilla/5.0 (menu-bot price check)'}
def read_price(html,rx=None):
    pats=[rx] if rx else [r'"price"\s*:\s*"?([\d][\d\s.,]*)',r'product:price:amount"\s+content="([\d.,\s]+)',r'itemprop="price"[^>]*content="([\d.,\s]+)']
    for p in pats:
        m=re.search(p,html)
        if m:
            s=m[1].strip().replace(' ','').replace('\xa0','')
            s=s.replace(',','.') if s.count(',')==1 and '.' not in s else s.replace(',','')
            try: return float(s)
            except ValueError: pass
def run(path='sources.json'):
    out={};ok=bad=0
    for e in json.load(open(path,encoding='utf8')):
        try:
            html=urllib.request.urlopen(urllib.request.Request(e['url'],headers=HDR),timeout=20).read().decode('utf8','ignore')
            p=read_price(html,e.get('regex'))
            if p and e['key'] in core.NAME: out.setdefault(e['store'],{})[e['key']]=round(p/float(e.get('pack_kg',1)));ok+=1
            else: bad+=1
        except Exception: bad+=1
        time.sleep(2)
    s=db.get(0)
    if s and not all(isinstance(v,dict) for v in s.values()): s={'default':s}
    for st,p in out.items(): s.setdefault(st,{}).update(p)
    db.put(0,s);return ok,bad
