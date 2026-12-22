import hmac,hashlib,json,time,svc,core,db
from urllib.parse import parse_qsl
from aiohttp import web
def make(token):
    def uid(r):
        d=dict(parse_qsl(r.headers.get('X-Init',''),keep_blank_values=True));h=d.pop('hash','')
        sec=hmac.new(b'WebAppData',token.encode(),hashlib.sha256).digest()
        ok=hmac.compare_digest(hmac.new(sec,'\n'.join(f'{k}={v}' for k,v in sorted(d.items())).encode(),hashlib.sha256).hexdigest(),h)
        if not ok or time.time()-int(d.get('auth_date',0))>86400: raise web.HTTPForbidden()
        return json.loads(d['user'])['id']
    async def app(r): return web.FileResponse('app.html')
    async def me(r):
        i=uid(r);u=db.get(i);l=u.get('lang','ru');a=svc.active(u)
        wk=[{'kcal':round(sum(core.R[x-1]['kcal'] for x in ids)*f),'meals':[{'id':x,'t':(core.R[x-1].get('title_uz') if l=='uz' and core.R[x-1].get('title_uz') else core.R[x-1]['title']),'kcal':round(core.R[x-1]['kcal']*f)} for x in ids]} for ids,f in u.get('week',[])]
        return web.json_response({'lang':l,'active':a,'days':max(0,int((u.get('until',0)-time.time())/86400)+1) if a else 0,'trial':bool(u.get('trial')),'week':wk,'kcal':core.target(u['goal'],u['kg'])+u.get('adj',0) if u.get('kg') else None})
    async def recipe(r):
        i=uid(r);u=db.get(i);n=int(r.match_info['id'])
        if not svc.active(u) and n not in (u.get('week') or [[[]]])[0][0]: raise web.HTTPPaymentRequired()
        x=core.R[n-1];uz=u.get('lang')=='uz' and x.get('steps_uz')
        return web.json_response({'t':x.get('title_uz') if uz else x['title'],'kcal':x['kcal'],'bju':x['bju'],'ing':x['ing_uz'] if uz else x['ing'],'steps':x['steps_uz'] if uz else x['steps']})
    async def photo(r):
        i=uid(r);return web.Response(body=core.watermark(f"food/{core.R[int(r.match_info['id'])-1]['page']}.jpg",i),content_type='image/jpeg')
    async def shopping(r):
        i=uid(r);u=db.get(i);g,t=svc.shop(u,u.get('lang','ru'));return web.json_response({'g':g,'total':t})
    async def plan(r):
        i=uid(r);b=await r.json();st,t=svc.build(i,int(b['budget']) if b.get('budget') else None,None,bool(b.get('prep')));return web.json_response({'status':st,'total':t})
    a=web.Application();a.add_routes([web.get('/app',app),web.get('/api/me',me),web.get('/api/recipe/{id}',recipe),web.get('/api/photo/{id}',photo),web.get('/api/shop',shopping),web.post('/api/plan',plan),web.get('/',lambda r:web.Response(text='ok'))]);return a
