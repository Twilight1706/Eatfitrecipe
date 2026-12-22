import time,core,db
def active(u): return u.get('until',0)>time.time()
def prices():
    best,who={},{}
    for s,p in db.get(0).items():
        if not isinstance(p,dict): s,p='default',db.get(0)
        for k,v in p.items():
            if isinstance(v,(int,float)) and (k not in best or v<best[k]): best[k],who[k]=v,s
    return best,who
def kcal(u): return core.target(u['goal'],u['kg'])+u.get('adj',0)
def eta(u):
    d=kcal(u)-28*u['kg']
    return None if u['goal']=='keep' or abs(d)<50 else round(abs(u['tg']-u['kg'])*7700/abs(d))
def today(): return time.strftime('%Y-%m-%d',time.gmtime(time.time()+5*3600))
def day_idx(u): return int((time.time()-time.mktime(time.strptime(u['wk'],'%Y-%m-%d')))//86400)%len(u['week'])
def build(i,budget=None,pantry=None,prep=False):
    u=db.get(i)
    if not u.get('kg'): return 'profile',0
    if not active(u) and u.get('trial'): return 'pay',0
    best,_=prices()
    res=core.plan(kcal(u),best,budget,pantry,u.get('excl',[]),prep=prep)
    if not res: return ('noprice' if budget else 'none'),0
    w,total=res
    if not active(u): w=w[:1];u['trial']=True
    u.update(week=[([r['id'] for r in d],f) for d,f in w],have=pantry or [],wk=time.strftime('%Y-%m-%d'),prep=prep);db.put(i,u)
    return ('over' if budget and total>budget else 'ok'),total
def shop(u,l):
    best,who=prices();w=[([core.R[x-1] for x in ids],f) for ids,f in u.get('week',[])]
    s=core.shopping(w,u.get('have',[]));g={};tot=0
    for k,v in sorted(s.items(),key=lambda x:-x[1]):
        c=v*best.get(k,0)/1000;tot+=c;g.setdefault(core.section(k),[]).append((core.NAME[k][l],round(v),round(c),who.get(k,'')))
    return g,tot

def prep_text(u,l):
    from texts import S
    i=0 if l=='uz' else 1;c={}
    for ids,f in u['week']:
        for x in ids: c[x]=c.get(x,0)+1
    return S['cook'][i]+'\n'+'\n'.join(f"• {((core.R[x-1].get('title_uz') if l=='uz' else core.R[x-1].get('title_ru')) or core.R[x-1]['title'])} — {n} {S['por'][i]}" for x,n in sorted(c.items(),key=lambda a:-a[1]))+'\n\n'+S['frz'][i]
