import json,os,urllib.request,urllib.error,db,core
def call(ask):
    import time
    if os.getenv('GEMINI_API_KEY'):   # free option
        m=os.getenv('GEMINI_MODEL','gemini-2.5-flash')
        q=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={os.environ['GEMINI_API_KEY']}",json.dumps({'contents':[{'parts':[{'text':ask}]}],'generationConfig':{'responseMimeType':'application/json'}}).encode(),{'content-type':'application/json'})
        for n in range(4):
            try: j=json.load(urllib.request.urlopen(q,timeout=90));time.sleep(6);return j['candidates'][0]['content']['parts'][0]['text']
            except urllib.error.HTTPError as e:
                if e.code!=429: raise
                time.sleep(30)
        raise RuntimeError('rate limit')
    q=urllib.request.Request('https://api.anthropic.com/v1/messages',json.dumps({'model':os.getenv('TRANSLATE_MODEL','claude-haiku-5-5'),'max_tokens':3000,'messages':[{'role':'user','content':ask}]}).encode(),
      {'x-api-key':os.environ['ANTHROPIC_API_KEY'],'anthropic-version':'2023-06-01','content-type':'application/json'})
    return ''.join(b.get('text','') for b in json.load(urllib.request.urlopen(q,timeout=90))['content'])
def one(r):
    ask=('Translate this Russian recipe into natural, correct Uzbek (Latin script, as used in Uzbekistan). The Russian text came from OCR: fix obvious typos (for example a "3" that should be "с"). Keep every number, unit and quantity exactly. Use common Uzbek food words. Reply with JSON only: {"title_ru":"the title with OCR typos fixed","title_uz":"","ing_uz":["one string per ingredient"],"steps_uz":"numbered steps separated by newlines"}\n'
         +json.dumps({k:r[k] for k in('title','ing','steps')},ensure_ascii=False))
    a=call(ask)
    d=json.loads(a[a.find('{'):a.rfind('}')+1]);assert d['title_ru'] and d['steps_uz'] and d['ing_uz'] and d['title_uz'];return d
def run():
    d=db.get(-4);bad=0
    for r in core.R:
        if str(r['id']) in d: continue
        try: d[str(r['id'])]=one(r)
        except Exception: bad+=1;continue
        if len(d)%10==0: db.put(-4,d);core.apply_uz(d)
    db.put(-4,d);core.apply_uz(d);return len(d),bad
