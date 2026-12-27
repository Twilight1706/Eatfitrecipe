import json,os,re,time,threading,urllib.request,urllib.error,db,core
LAST_ERR='';_model=None
def _key(): return os.environ.get('GEMINI_API_KEY','')
def list_models():
    j=json.load(urllib.request.urlopen(f"https://generativelanguage.googleapis.com/v1beta/models?pageSize=200&key={_key()}",timeout=30))
    return [m['name'].split('/')[-1] for m in j.get('models',[]) if 'generateContent' in m.get('supportedGenerationMethods',[])]
BAN=('image','tts','live','audio','embedding','thinking','exp','vision','robotics','computer','gemma')
_bad={};_cache={'t':0,'ms':[]}
def ranked(ms):
    def sc(n):
        s=10 if 'flash' in n else 0
        if 'lite' in n: s-=3
        v=re.findall(r'\d+(?:\.\d+)?',n);return s+(float(v[0]) if v else 0)+(0.5 if 'latest' in n else 0)
    return sorted([m for m in ms if not any(x in m for x in BAN)],key=sc,reverse=True)
def pick(ms):
    r=ranked(ms);return r[0] if r else None
def _models():
    import time
    if time.time()-_cache['t']>600:
        try: _cache.update(t=time.time(),ms=list_models())
        except Exception: pass
    return _cache['ms']
def call(ask,pace=6,retry=True):
    global _model,LAST_ERR
    import time
    if _key():   # free option: Google Gemini. Tries several models: free quota differs per model.
        now=time.time();order=[]
        for m in (_model,os.getenv('GEMINI_MODEL')):
            if m and m not in order and _bad.get(m,0)<now: order.append(m)
        order+=[m for m in ranked(_models()) if m not in order and _bad.get(m,0)<now]
        if not order: order=['gemini-2.5-flash']
        errs=[]
        for m in order[:7]:
            q=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={_key()}",json.dumps({'contents':[{'parts':[{'text':ask}]}],'generationConfig':{'responseMimeType':'application/json','maxOutputTokens':8192}}).encode(),{'content-type':'application/json'})
            try:
                j=json.load(urllib.request.urlopen(q,timeout=90))
                try: txt=j['candidates'][0]['content']['parts'][0]['text']
                except (KeyError,IndexError): errs.append(f'{m}: no text returned');_bad[m]=now+600;continue
                _model=m;LAST_ERR='';time.sleep(pace);return txt
            except urllib.error.HTTPError as e:
                body=e.read().decode('utf8','ignore')[:200].replace('\n',' ');errs.append(f'{m}: HTTP {e.code} {body}')
                if e.code==400 and 'API key' in body: break          # the key itself is wrong: no model will work
                if e.code in(429,404,400): _bad[m]=now+(900 if e.code==429 else 3600);continue   # no quota / unknown model: try the next one
                if e.code in(500,502,503,504): _bad[m]=now+60;continue                            # model overloaded: try the next one
                break
            except (OSError,ValueError) as e: errs.append(f'{m}: {e!r}'[:200]);_bad[m]=now+60;continue   # timeout / network
        if retry and pace and any(x in y for y in errs for x in('HTTP 500','HTTP 502','HTTP 503','HTTP 504')):
            time.sleep(65);return call(ask,pace,False)   # bulk run only: all busy, wait and try once more
        LAST_ERR=' || '.join(errs)[:700];print('TRANSLATE ERROR',LAST_ERR,flush=True);raise RuntimeError(LAST_ERR)
    q=urllib.request.Request('https://api.anthropic.com/v1/messages',json.dumps({'model':os.getenv('TRANSLATE_MODEL','claude-haiku-5-5'),'max_tokens':3000,'messages':[{'role':'user','content':ask}]}).encode(),
      {'x-api-key':os.environ['ANTHROPIC_API_KEY'],'anthropic-version':'2023-06-01','content-type':'application/json'})
    try: return ''.join(b.get('text','') for b in json.load(urllib.request.urlopen(q,timeout=90))['content'])
    except Exception as e: LAST_ERR='Anthropic: '+repr(e)[:300];print('TRANSLATE ERROR',LAST_ERR,flush=True);raise
def one(r,pace=6):
    ask=('Translate this Russian recipe into natural, correct Uzbek (Latin script, as used in Uzbekistan). The Russian text came from OCR: fix obvious typos (for example a "3" that should be "с"). Keep every number, unit and quantity exactly. Use common Uzbek food words. Reply with JSON only: {"title_ru":"the title with OCR typos fixed","title_uz":"","ing_uz":["one string per ingredient"],"steps_uz":"numbered steps separated by newlines"}\n'
         +json.dumps({k:r[k] for k in('title','ing','steps')},ensure_ascii=False))
    a=call(ask,pace)
    d=json.loads(a[a.find('{'):a.rfind('}')+1]);assert d.get('steps_uz') and d.get('ing_uz') and d.get('title_uz'),'incomplete translation: '+str(list(d))
    if not d.get('title_ru'): d.pop('title_ru',None)
    return d
_running=threading.Lock()
def _save(rid,d):
    """Save one translation at once, re-reading first so nothing else is overwritten."""
    with _save_lock:
        s=db.get(-4);s.setdefault(str(rid),{}).update(d);db.put(-4,s);core.apply_uz({str(rid):d})
def _done(): return sum(1 for r in core.R if r.get('steps_uz'))
def run():
    if not _running.acquire(blocking=False): return _done(),0   # already running
    try:
        core.apply_uz(db.get(-4));bad=row=0
        for r in core.R:
            if r.get('steps_uz'): continue
            try: _save(r['id'],one(r));row=0;print('TRANSLATED',_done(),'/',len(core.R),flush=True)
            except Exception as e:
                bad+=1;row+=1;print('TRANSLATE FAILED',r['id'],repr(e)[:300],flush=True)
                if row>=5: break        # limit is used up: stop, press the button later
                time.sleep(300)
        return _done(),bad
    finally: _running.release()

_lock=threading.Lock();_save_lock=threading.Lock()
def available(): return bool(os.getenv('GEMINI_API_KEY') or os.getenv('ANTHROPIC_API_KEY'))
def ensure(r):
    """Translate one recipe on first view and keep it in the database."""
    if r.get('steps_uz'): return True
    if not available(): return False
    with _lock:
        if r.get('steps_uz'): return True
        try: d=one(r,pace=0)
        except Exception: return False
        _save(r['id'],d);return True
def titles():
    todo=[r for r in core.R if not r.get('title_uz')]
    for i in range(0,len(todo),40):
        b=todo[i:i+40]
        ask='Translate these Russian recipe titles into natural Uzbek (Latin script). Fix obvious OCR typos. Reply with JSON only: {"<id>":"<title in Uzbek>"}\n'+json.dumps({str(r['id']):r['title'] for r in b},ensure_ascii=False)
        try: a=call(ask);d={k:v for k,v in json.loads(a[a.find('{'):a.rfind('}')+1]).items() if k.isdigit() and isinstance(v,str)}
        except Exception: continue
        s=db.get(-4)
        for k,v in d.items(): s.setdefault(k,{})['title_uz']=v
        db.put(-4,s);core.apply_uz({k:{'title_uz':v} for k,v in d.items()})

def diagnose():
    k=_key();a=os.environ.get('ANTHROPIC_API_KEY','')
    if not k and not a: return 'No GEMINI_API_KEY or ANTHROPIC_API_KEY is visible to the running bot. Add it in Render > Environment (exact name, no spaces) and wait until the service shows Live again.'
    out=[f"Key found: {'Gemini' if k else 'Anthropic'} (ends …{(k or a)[-4:]})"]
    try:
        d=one(core.R[25],pace=0);out.append(f"Test OK with model {_model or os.getenv('GEMINI_MODEL') or 'default'}. Sample title: {d['title_uz']}")
    except Exception as e: out.append('FAILED: '+(LAST_ERR or repr(e))[:600])
    if k:
        try: out.append('Models your key can use: '+', '.join(list_models()[:10]))
        except Exception as e: out.append('Could not list models: '+repr(e)[:200])
    mp=core.missing_photos()
    out.append(f"Recipe photos missing on the server: {len(mp)}"+(' (copy the food_new_photos files into the food folder)' if mp else ''))
    out.append(f"Recipes translated so far: {sum(1 for r in core.R if r.get('steps_uz'))}/{len(core.R)}")
    return '\n'.join(out)
