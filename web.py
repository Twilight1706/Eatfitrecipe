import hmac,hashlib,json,time,asyncio,svc,core,db,trans
from urllib.parse import parse_qsl
from aiohttp import web
@web.middleware
async def nocache(request,handler):
    x=await handler(request)
    x.headers.setdefault("Cache-Control","no-store");return x
def make(token):
    def uid(r):
        d=dict(parse_qsl(r.headers.get('X-Init') or r.query.get('i',''),keep_blank_values=True));h=d.pop('hash','')
        sec=hmac.new(b'WebAppData',token.encode(),hashlib.sha256).digest()
        ok=hmac.compare_digest(hmac.new(sec,'\n'.join(f'{k}={v}' for k,v in sorted(d.items())).encode(),hashlib.sha256).hexdigest(),h)
        if not ok or time.time()-int(d.get('auth_date',0))>86400: raise web.HTTPForbidden()
        return json.loads(d['user'])['id']
    async def app(r): return web.FileResponse('app.html')
    async def me(r):
        i=uid(r);u=db.get(i);l=u.get('lang','ru');a=svc.active(u)
        wk=[{'kcal':round(sum(core.R[x-1]['kcal'] for x in ids)*f),'meals':[{'id':x,'t':((core.R[x-1].get('title_uz') if l=='uz' else core.R[x-1].get('title_ru')) or core.R[x-1]['title']),'kcal':round(core.R[x-1]['kcal']*f)} for x in ids]} for ids,f in u.get('week',[])]
        return web.json_response({'lang':l,'active':a,'days':max(0,int((u.get('until',0)-time.time())/86400)+1) if a else 0,'trial':bool(u.get('trial')),'week':wk,'kcal':svc.kcal(u) if u.get('kg') and u.get('goal') else None,'uid':i,'today':svc.day_idx(u) if u.get('week') else 0,'prof':{k:u.get(k) for k in('goal','h','kg','tg')}})
    def gate(u,n):
        if not svc.active(u) and n not in (u.get('week') or [[[]]])[0][0]: raise web.HTTPPaymentRequired()
    async def recipe(r):
        i=uid(r);u=db.get(i);n=int(r.match_info['id']);l=r.query.get('lang') if r.query.get('lang') in('uz','ru') else u.get('lang','ru');gate(u,n)
        x=core.R[n-1]
        if l=='uz' and not x.get('steps_uz'):
            ok=trans.available() and await asyncio.get_running_loop().run_in_executor(None,trans.ensure,x)
            if not ok:
                z=db.get(-8)
                if time.time()-z.get('t',0)>3600: db.put(-8,{'err':trans.LAST_ERR or 'no API key is visible to the running service','t':time.time(),'sent':False})
        uz=l=='uz' and x.get('steps_uz');have=set(r.query.get('have','').split(','))|{'yog‘'}
        ru=x['ing'];disp=x['ing_uz'] if uz and len(x.get('ing_uz',[]))==len(ru) else ru;lines=[];hv=[];ms=[]
        for a,b in zip(ru,disp):
            ks=[k for s in core.segs(a) for k in core.keys(s)];m=[k for k in ks if k not in have]
            hv+=[k for k in ks if k in have];ms+=m;lines.append({'t':b,'h':None if not ks else not m})
        nm=lambda k:core.NAME[k][l];hv=sorted({nm(k) for k in hv});mk=sorted(set(ms))
        return web.json_response({'t':(x.get('title_uz') if l=='uz' else x.get('title_ru')) or x['title'],'kcal':x['kcal'],'tr':bool(uz) if l=='uz' else True,'bju':x['bju'],'p100':bool(x.get('per100')),'sv':x.get('serv_g'),'adapted':bool(x.get('adapted')),'lines':lines,'have':hv,'miss':[nm(k) for k in mk],'mk':mk,'steps':x['steps_uz'] if uz else x['steps']})
    async def photo(r):
        i=uid(r);n=int(r.match_info['id']);gate(db.get(i),n)
        return web.Response(body=core.clean(f"food/{core.R[n-1]['page']}.jpg",i),content_type='image/jpeg')
    async def setlang(r):
        i=uid(r);b=await r.json();u=db.get(i)
        if b.get('lang') in('uz','ru'): u['lang']=b['lang'];db.put(i,u)
        return web.json_response({'lang':u.get('lang','ru')})
    async def shopping(r):
        i=uid(r);u=db.get(i);g,t=svc.shop(u,u.get('lang','ru'));return web.json_response({'g':g,'total':t})
    async def plan(r):
        i=uid(r);b=await r.json();st,t=svc.build(i,int(b['budget']) if b.get('budget') else None,None,bool(b.get('prep')));return web.json_response({'status':st,'total':t})
    def paid(r):
        i=uid(r)
        if not svc.active(db.get(i)): raise web.HTTPPaymentRequired()
        return i
    async def info(r): return web.json_response({'uname':r.app.get('uname','')})
    async def pantry(r):
        paid(r)
        ing=[{'k':g[1],'uz':g[1],'ru':g[2],'c':core.section(g[1])} for g in core.G]
        rec=[{'id':x['id'],'ru':x.get('title_ru') or x['title'],'uz':x.get('title_uz') or '','kcal':x['kcal'],'p':(x['bju'] or [0])[0],'p100':bool(x.get('per100')),'sv':x.get('serv_g'),'items':sorted(x['ik'] or x['all'])} for x in core.R if not x['check'] and x['all']]
        return web.json_response({'ing':ing,'rec':rec,'uname':r.app.get('uname','')})
    async def pimg(r):
        paid(r);return web.Response(body=core.thumb(int(r.match_info['id'])),content_type='image/jpeg',headers={'Cache-Control':'private, max-age=3600'})
    async def page(r): return web.FileResponse('app.html')
    a=web.Application(middlewares=[nocache]);a.add_routes([web.get('/app',app),web.get('/api/me',me),web.get('/api/recipe/{id}',recipe),web.get('/api/photo/{id}',photo),web.get('/api/shop',shopping),web.post('/api/plan',plan),web.post('/api/lang',setlang),web.get('/',page),web.get('/pantry',page),web.get('/health',lambda r:web.Response(text='ok')),web.get('/api/pantry',pantry),web.get('/api/info',info),web.get('/api/pimg/{id}',pimg)]);return a
