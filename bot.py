import asyncio,os,time,html,random
from urllib.parse import quote
from aiogram import Bot,Dispatcher,F
from aiogram.client.default import DefaultBotProperties
from aiogram.types import *
from aiogram.filters import Command,CommandStart
from aiohttp import web
import core,db,svc,trans,web as webapp
from texts import S,CMD
TOKEN=os.environ['BOT_TOKEN'];ADMIN=int(os.environ['ADMIN_ID']);CARD=os.getenv('CARD','0000 0000 0000 0000')
BASE=os.getenv('BASE_URL','').rstrip('/');PROV=os.getenv('PROVIDER_TOKEN','')
TARIFF={'week':(7,int(os.getenv('WEEK_PRICE',29000))),'month':(30,int(os.getenv('MONTH_PRICE',89000)))}
dp=Dispatcher();active=svc.active
def tx(l,_k,**f):
    v=S[_k][0 if l=='uz' else 1];return v.format(**f) if f else v
def kb(rows): return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=a,callback_data=b) for a,b in r] for r in rows])
def L(u): return u.get('lang','ru')
ACTS=('menu','budget','prep','pantry','today','water','profile','sub','tools','app')
def main(l):
    k=[[KeyboardButton(text=tx(l,a)),KeyboardButton(text=tx(l,b))] for a,b in (('menu','budget'),('prep','pantry'),('today','water'),('profile','sub'))]
    k.append([KeyboardButton(text=tx(l,'tools'))]+([KeyboardButton(text=tx(l,'app'))] if BASE else []))
    return ReplyKeyboardMarkup(resize_keyboard=True,keyboard=k)
def done(u): return all(u.get(k) for k in('lang','goal','h','kg','tg'))
def fp(i): return ''.join('\u200b' if b=='0' else '\u200c' for b in bin(i)[2:])+'\u2060'   # invisible per-user mark in recipe text
UZ={g[1].split()[0].split('/')[0]:g[1] for g in core.G}
def parse_products(s):
    out=set()
    for w in s.lower().split(','):
        w=w.strip().replace("'",'‘');g=core.key(w)
        k=g[1] if g else next((v for p,v in UZ.items() if w.startswith(p)),None)
        if k: out.add(k)
    return list(out)
def title(r,l): return (r.get('title_uz') if l=='uz' else r.get('title_ru')) or r['title']
def bmi(u): return u['kg']/(u['h']/100)**2
def wgoal(u): return round(35*u['kg']/50)*50
def summary(u):
    l=L(u);d=svc.eta(u);eta=tx(l,'eta',d=d,w=round(d/7),a=u['kg'],c=u['tg']) if d else tx(l,'etakeep')
    return tx(l,'summary',b=f'{bmi(u):.1f}',k=svc.kcal(u),p=round((1.4 if u['goal']=='keep' else 1.8)*u['kg']),w=wgoal(u),eta=eta)+'\n\n'+tx(l,'note')
async def edit(m,text,rows):
    try: await m.edit_text(text,reply_markup=kb(rows))
    except Exception: pass
LANG=kb([[('O‘zbek','l:uz'),('Русский','l:ru')]])
def goals(l): return kb([[(tx(l,g),'g:'+g)] for g in('lose','keep','gain')])

# ---- onboarding and profile
async def onboard(m,i):
    u=db.get(i);l=L(u);k=next((k for k in('lang','goal','h','kg','tg') if not u.get(k)),None)
    if k is None: return await m.answer(summary(u),reply_markup=main(l))
    if k=='lang': return await m.answer('Tilni tanlang / Выберите язык',reply_markup=LANG)
    if k=='goal': return await m.answer(tx(l,'goal'),reply_markup=goals(l))
    u['state']=k;db.put(i,u);await m.answer(tx(l,{'h':'askh','kg':'askkg','tg':'asktg'}[k]))
@dp.message(CommandStart())
async def start(m,bot:Bot):
    i=m.from_user.id;u=db.get(i);p=(m.text.split()+[''])[1]
    if not u and p.startswith('ref') and p[3:].isdigit() and int(p[3:])!=i: u['ref']=int(p[3:]);db.put(i,u)
    if BASE:
        try: await bot.set_chat_menu_button(i,MenuButtonWebApp(text='App',web_app=WebAppInfo(url=BASE+'/app')))
        except Exception as e: print('menu button error',e)
    if done(u):
        await m.answer(tx(L(u),'back'),reply_markup=main(L(u)))
        if p[:1]=='r' and p[1:].isdigit() and 0<int(p[1:])<=len(core.R): await show_recipe(m,i,int(p[1:]))
        return
    await onboard(m,i)
@dp.callback_query(F.data.startswith(('l:','g:')))
async def pick(c):
    i=c.from_user.id;u=db.get(i);k,v=c.data.split(':');await c.answer()
    if k=='l': u['lang']=v
    else:
        old=u.get('goal');l=L(u)
        if v=='lose' and u.get('h') and u.get('kg') and bmi(u)<18.5: v='keep';await c.message.answer(tx(l,'bmilow',b=f'{bmi(u):.1f}'))
        u['goal']=v
        if v=='keep' and u.get('kg'): u['tg']=u['kg']
        elif v!=old and v!='keep': u['tg']=None
        if v!=old: u['adj']=0
    db.put(i,u)
    if done(u): await c.message.answer(tx(L(u),'saved')+'\n\n'+summary(u),reply_markup=main(L(u)))
    else: await onboard(c.message,i)
async def show_profile(m,i):
    u=db.get(i);l=L(u)
    t=tx(l,'pcard',g=tx(l,u['goal']),h=u['h'],kg=u['kg'],tg=u['tg'],lang={'uz':'O‘zbek','ru':'Русский'}[l],rem=tx(l,'off' if u.get('mute') else 'on'))
    await m.answer(t,reply_markup=kb([[(tx(l,'pf_lang'),'pf:lang'),(tx(l,'pf_goal'),'pf:goal')],[(tx(l,'pf_h'),'pf:h'),(tx(l,'pf_kg'),'pf:kg')],[(tx(l,'pf_tg'),'pf:tg'),(tx(l,'pf_ex'),'pf:ex')],[(tx(l,'pf_rem'),'pf:rem')]]))
@dp.callback_query(F.data.startswith('pf:'))
async def pf(c):
    i=c.from_user.id;u=db.get(i);l=L(u);k=c.data[3:];await c.answer()
    if k=='lang': return await c.message.answer('Tilni tanlang / Выберите язык',reply_markup=LANG)
    if k=='goal' or (k=='tg' and u.get('goal')=='keep'): return await c.message.answer(tx(l,'goal'),reply_markup=goals(l))
    if k=='rem': u['mute']=not u.get('mute');db.put(i,u);return await show_profile(c.message,i)
    u['state']='excl' if k=='ex' else k;db.put(i,u)
    await c.message.answer(tx(l,{'h':'askh','kg':'askkg','tg':'asktg','ex':'aske'}[k]))
async def numeric(m,i,u,st,s):
    l=L(u)
    try: v=float(s.replace(',','.'));lo,hi={'h':(120,230),'kg':(35,250),'tg':(35,250)}[st];assert lo<=v<=hi
    except (ValueError,AssertionError): return await m.answer(tx(l,'bad'))
    if st=='tg':
        if u['goal']=='lose' and v>=u['kg']: return await m.answer(tx(l,'badlose'))
        if u['goal']=='gain' and v<=u['kg']: return await m.answer(tx(l,'badgain'))
        mn=round(18.5*(u['h']/100)**2,1)
        if v<mn: return await m.answer(tx(l,'bmi',kg=mn))
    msgs=[]
    if st=='h': u['h']=int(v)
    elif st=='tg': u['tg']=round(v,1)
    else:
        had=u.get('kg');u['kg']=round(v,1);wl=u.setdefault('wl',[]);wl.append([time.time(),u['kg']]);del wl[:-60]
        if u['goal']=='keep': u['tg']=u['kg']
        if u.get('h') and u['goal']=='lose' and bmi(u)<18.5: u.update(goal='keep',tg=u['kg']);msgs.append(tx(l,'bmilow',b=f'{bmi(u):.1f}'))
        if had and u.get('tg') and ((u['goal']=='lose' and u['kg']<=u['tg']) or (u['goal']=='gain' and u['kg']>=u['tg'])): u.update(goal='keep',tg=u['kg']);msgs.append(tx(l,'reached'))
        old=[w for w in wl[:-1] if time.time()-w[0]>=13*86400]
        if had and old and u['goal']!='keep':
            diff=u['kg']-old[-1][1];n=0
            if u['goal']=='lose' and diff>-0.2 and u.get('adj',0)>-300: n=-100
            if u['goal']=='gain' and diff<0.2 and u.get('adj',0)<300: n=150
            if n: u['adj']=u.get('adj',0)+n;msgs.append(tx(l,'wup',n=n))
    u['state']='';db.put(i,u)
    for x in msgs: await m.answer(x)
    if done(u): await m.answer(tx(l,'saved')+'\n\n'+summary(u),reply_markup=main(l))
    else: await onboard(m,i)

# ---- menu
async def send_menu(m,i,budget=None,pantry=None,prep=False):
    u=db.get(i);l=L(u);st,total=svc.build(i,budget,pantry,prep);u=db.get(i)
    if st=='profile': return await onboard(m,i)
    if st=='pay': return await subscribe(m,l,u)
    if st in('noprice','none'): return await m.answer(tx(l,st))
    if st=='over': await m.answer(tx(l,'over'))
    await show_day(m,u,0)
    if u.get('prep'): await m.answer(svc.prep_text(u,l))
    if budget and active(u): await m.answer(f"{tx(l,'total')}: {total:,.0f}")
async def show_day(m,u,n,edit_=False):
    l=L(u);ids,f=u['week'][n];rs=[core.R[x-1] for x in ids]
    p=sum((r['bju'] or [0])[0] for r in rs)*f
    text=f"<b>{tx(l,'dayn',n=n+1)}</b> · ≈{sum(r['kcal'] for r in rs)*f:.0f} kcal · 🥩 {p:.0f} g · ×{f}\n"+''.join(f"\n• {html.escape(title(r,l))} ({r['kcal']*f:.0f})" for r in rs)
    rows=[[(title(r,l)[:34],f"r:{r['id']}:{n}"),(tx(l,'swap'),f"s:{r['id']}:{n}")] for r in rs]+[[(str(d+1),f'd:{d}') for d in range(len(u['week']))],[(tx(l,'shop'),'shop')]]
    if edit_: await edit(m,text,rows)
    else: await m.answer(text,reply_markup=kb(rows),protect_content=True)
async def shop_text(u):
    l=L(u);g,tot=svc.shop(u,l)
    s='\n\n'.join(e+'\n'+'\n'.join(f"• {n}: {w} g"+(f" · ≈{c:,}"+(f" ({st})" if st else '') if c else '') for n,w,c,st in a) for e,a in g.items())
    return (s+f"\n\n≈ {tot:,.0f}") if tot else s or '✓'
async def subscribe(m,l,u=None):
    u=u or db.get(m.chat.id);days=int((u.get('until',0)-time.time())/86400)+1
    st=f"{tx(l,'active')}: {days} {tx(l,'day')}" if active(u) else tx(l,'inactive')
    await m.answer(f"⭐ {st}\n\n{tx(l,'need')}",reply_markup=kb([[(f"{d} {tx(l,'day')} · {s:,} so'm",'buy:'+k)] for k,(d,s) in TARIFF.items()]))
async def show_recipe(m,i,rid):
    u=db.get(i);l=L(u)
    if not active(u) and rid not in (u.get('week') or [[[]]])[0][0]: return await subscribe(m,l,u)
    n=u.get('views',{});d=svc.today()
    if n.get('d')!=d: n={'d':d,'n':0}
    if n['n']>=40:
        if not n.get('al'): n['al']=1;u['views']=n;db.put(i,u);await m.bot.send_message(ADMIN,f"⚠️ {u.get('name','?')} ({i}) hit the daily recipe limit",parse_mode=None)
        return await m.answer(tx(l,'limit'))
    n['n']+=1;u['views']=n;db.put(i,u)
    r=core.R[rid-1]
    if l=='uz' and not r.get('steps_uz') and trans.available():
        await m.bot.send_chat_action(m.chat.id,'typing')
        if not await asyncio.get_running_loop().run_in_executor(None,trans.ensure,r):
            z=db.get(-7)
            if time.time()-z.get('t',0)>3600: db.put(-7,{'t':time.time()});await m.bot.send_message(ADMIN,'⚠️ Uzbek translation failed: '+(trans.LAST_ERR or 'unknown error')[:500]+'\nSend /testtranslate for details.',parse_mode=None)
    b=r['bju'] or ['?']*3;uz=l=='uz' and r.get('steps_uz')
    note=tx(l,'per100') if r.get('per100') else (tx(l,'serv',g=r['serv_g']) if r.get('serv_g') else '')
    cap=f"<b>{html.escape(title(r,l))}</b>\n🔥 {r['kcal']} kcal"+(f" ({note})" if note else '')+f" · 🥩 {b[0]} g · 🧈 {b[1]} g · 🍚 {b[2]} g"+(('\n'+tx(l,'adapted')) if r.get('adapted') else '')
    await m.answer_photo(BufferedInputFile(core.watermark(f"food/{r['page']}.jpg",i),'meal.jpg'),caption=cap,protect_content=True)
    ing=r['ing_uz'] if uz else r['ing'];st=r['steps_uz'] if uz else r['steps']
    await m.answer(html.escape(('\n'.join('• '+x for x in ing)+'\n\n'+st)[:3900])+fp(i),protect_content=True,reply_markup=kb([[('👍',f"f:{rid}:0"),('👎',f"f:{rid}:1"),('⭐',f"fv:{rid}")]]))
@dp.callback_query(F.data.startswith(('d:','r:','s:','f:','fv:','shop')))
async def view(c):
    i=c.from_user.id;u=db.get(i);l=L(u);m=c.message;p=c.data.split(':')
    if p[0]=='fv':
        fv=u.setdefault('fav',[]);rid=int(p[1])
        if rid not in fv: fv.append(rid);db.put(i,u)
        return await c.answer(tx(l,'faved'))
    await c.answer()
    if p[0]=='f':
        s=db.get(-1);v=s.setdefault(p[1],[0,0]);v[int(p[2])]+=1;db.put(-1,s);return await m.edit_reply_markup(reply_markup=kb([[('⭐',f"fv:{p[1]}")]]))
    if p[0]=='r': return await show_recipe(m,i,int(p[1]))
    if not u.get('week'): return
    if p[0]=='d': return await show_day(m,u,min(int(p[1]),len(u['week'])-1),edit_=True)
    if p[0]=='shop':
        x=await shop_text(u);bn=(await c.bot.me()).username
        return await m.answer(x,reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=tx(l,'share'),url='https://t.me/share/url?url='+quote('https://t.me/'+bn)+'&text='+quote(x[:1500]))]]))
    n=int(p[2]);ids=u['week'][n][0];rid=int(p[1])
    if not active(u): return await subscribe(m,l,u)
    if rid in ids: ids[ids.index(rid)]=core.swap(rid,ids,u.get('excl',[]));db.put(i,u);await show_day(m,u,n,edit_=True)

# ---- daily tracking
def checkin(u):
    d=svc.today();y=time.strftime('%Y-%m-%d',time.gmtime(time.time()+5*3600-86400))
    if u.get('last')==d: return 0
    u['streak']=u.get('streak',0)+1 if u.get('last')==y else 1;u['last']=d;u['best']=max(u.get('best',0),u['streak']);u['ci']=(u.get('ci',[])+[d])[-30:]
    return u['streak'] if u['streak'] in(3,7,14,30,60,100) else 0
def tday(u):
    n=svc.day_idx(u);ids,f=u['week'][n];ate=u['ate'] if u.get('ate',{}).get('d')==svc.today() else {'d':svc.today(),'ids':[]}
    rs=[core.R[x-1] for x in ids];ea=[r for r in rs if r['id'] in ate['ids']];l=L(u)
    return tx(l,'tday',d=n+1,e=round(sum(r['kcal'] for r in ea)*f),t=svc.kcal(u),p=round(sum((r['bju'] or [0])[0] for r in ea)*f),s=u.get('streak',0)),[[(('✅ ' if r['id'] in ate['ids'] else '⬜ ')+title(r,l)[:34],f"e:{r['id']}")] for r in rs],ate
async def show_today(m,i):
    u=db.get(i)
    if not u.get('week'): return await m.answer(tx(L(u),'nomenu'))
    t,rows,_=tday(u);await m.answer(t,reply_markup=kb(rows))
@dp.callback_query(F.data.startswith('e:'))
async def eat(c):
    i=c.from_user.id;u=db.get(i);await c.answer()
    if not u.get('week'): return
    rid=int(c.data[2:]);_,_,ate=tday(u)
    if rid in ate['ids']: ate['ids'].remove(rid)
    else:
        ate['ids'].append(rid);b=checkin(u)
        if b: await c.message.answer(tx(L(u),'badge',s=b))
    u['ate']=ate;db.put(i,u);t,rows,_=tday(u);await edit(c.message,t,rows)
def wrows(): return [[('+250','w:250'),('+500','w:500'),('↩️','w:0')]]
@dp.callback_query(F.data.startswith('w:'))
async def wadd(c):
    i=c.from_user.id;u=db.get(i);n=int(c.data[2:]);await c.answer();w=u['water']['ml'] if u.get('water',{}).get('d')==svc.today() else 0
    u['water']={'d':svc.today(),'ml':w+n if n else 0};db.put(i,u);await edit(c.message,tx(L(u),'wtr',a=u['water']['ml'],g=wgoal(u)),wrows())
async def show_progress(m,u):
    l=L(u);wl=u.get('wl',[])
    if len(wl)<2: return await m.answer(tx(l,'noprog'))
    await m.answer_photo(BufferedInputFile(core.chart(wl,u['tg']),'p.png'),caption=tx(l,'prog',a=wl[0][1],b=wl[-1][1],d=wl[-1][1]-wl[0][1],t=u['tg']))
async def results(m,u,ids,head=None):
    l=L(u)
    if not ids: return await m.answer(tx(l,'nores'))
    await m.answer(head or '👇',reply_markup=kb([[(title(core.R[x-1],l)[:48],f'r:{x}:0')] for x in ids[:8]]))
def allowed(u): return [r for r in core.R if not r['check'] and not r['all']&set(u.get('excl',[]))]
def search(u,q):
    q=q.lower().strip();return [r['id'] for r in allowed(u) if q in (r['title']+' '+(r.get('title_uz') or '')).lower() or any(q in core.NAME[k]['ru'].lower() or q in core.NAME[k]['uz'].lower() for k in r['all'])]
async def compare(m,u):
    l=L(u)
    if not u.get('week'): return await m.answer(tx(l,'nomenu'))
    s=core.shopping([([core.R[x-1] for x in ids],f) for ids,f in u['week']],u.get('have',[]));rows=[]
    for n,p in db.get(0).items():
        if isinstance(p,dict): h={k:g for k,g in s.items() if k in p};rows.append((len(s)-len(h),sum(g*p[k]/1000 for k,g in h.items()),n))
    await m.answer('\n'.join(f"🏪 {n}: ≈{t:,.0f}"+(tx(l,'cmpm',n=ms) if ms else '') for ms,t,n in sorted(rows)) if rows else tx(l,'cmpn'))
def redeem(i,code):
    P=db.get(-3);c=P.get(code.strip().upper());u=db.get(i);k=code.strip().upper()
    if not c or c['used']>=c['max'] or k in u.get('promos',[]): return 0
    c['used']+=1;db.put(-3,P);u.setdefault('promos',[]).append(k);u['until']=max(time.time(),u.get('until',0))+c['d']*86400;u['warned']=False;db.put(i,u);return c['d']
async def tools(m,l):
    ks=['progress','favs','protein','random','search','compare','top','promo','support','ref']
    lab={'progress':'📈 '+('Jarayon' if l=='uz' else 'Прогресс')}
    await m.answer(tx(l,'toolst'),reply_markup=kb([[(lab.get(k) or tx(l,k),'tl:'+k) for k in ks[j:j+2]] for j in range(0,len(ks),2)]))
@dp.callback_query(F.data.startswith('tl:'))
async def tl(c): await c.answer();await do(c.data[3:],c.message,c.from_user.id)
async def do(act,m,i,arg=''):
    u=db.get(i);l=L(u)
    if act not in('promo','support') and not done(u): return await onboard(m,i)
    async def ask(state,key):
        u['state']=state;db.put(i,u);await m.answer(tx(l,key))
    if act=='menu': return await send_menu(m,i)
    if act=='prep': return await send_menu(m,i,prep=True)
    if act=='budget': return await ask('budget','askb')
    if act=='pantry': return await ask('pantry','askp')
    if act=='today': return await show_today(m,i)
    if act=='water':
        w=u['water']['ml'] if u.get('water',{}).get('d')==svc.today() else 0;return await m.answer(tx(l,'wtr',a=w,g=wgoal(u)),reply_markup=kb(wrows()))
    if act=='profile': return await show_profile(m,i)
    if act=='sub': return await subscribe(m,l,u)
    if act=='tools': return await tools(m,l)
    if act=='progress': return await show_progress(m,u)
    if act=='favs': return await results(m,u,u.get('fav',[])[::-1],tx(l,'favs')) if u.get('fav') else await m.answer(tx(l,'nofav'))
    if act=='protein':
        pr=sorted([r for r in allowed(u) if r['bju'] and r['type']!='c' and 200<=r['kcal']<=700],key=lambda r:-r['bju'][0]/r['kcal']);return await results(m,u,[r['id'] for r in pr],tx(l,'ptitle'))
    if act=='random':
        a=[r for r in allowed(u) if r['type']!='c'];return await show_recipe(m,i,random.choice(a)['id']) if a else None
    if act=='search':
        if arg: return await results(m,u,search(u,arg))
        return await ask('search','asks')
    if act=='compare': return await compare(m,u)
    if act=='top':
        U=sorted([x for x in db.users() if x[1].get('streak',0)>0 and x[1].get('last',0)>=time.strftime('%Y-%m-%d',time.gmtime(time.time()+5*3600-86400))],key=lambda x:-x[1]['streak'])[:10]
        return await m.answer(tx(l,'ttitle')+'\n'+'\n'.join(f"{n+1}. {(x.get('name') or '?')[:1]}*** · 🔥 {x['streak']}" for n,(j,x) in enumerate(U)))
    if act=='promo':
        if arg: d=redeem(i,arg);return await m.answer(tx(l,'prok',d=d) if d else tx(l,'prbad'))
        return await ask('promo','askpr')
    if act=='support':
        if arg: await m.bot.send_message(ADMIN,f"💬 {u.get('name','?')} · {i}:\n{arg}\n\n/say {i} ...",parse_mode=None);return await m.answer(tx(l,'supok'))
        return await ask('support','asksup')
    if act=='ref': return await m.answer(tx(l,'reft',link=f"https://t.me/{(await m.bot.me()).username}?start=ref{i}"))
    if act=='app':
        if not BASE: return await m.answer('BASE_URL is not set')
        return await m.answer(tx(l,'app'),reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=tx(l,'app'),web_app=WebAppInfo(url=BASE+'/app'))]]))
CMDACT={'menu':'menu','today':'today','water':'water','progress':'progress','search':'search','favorites':'favs','protein':'protein','random':'random','compare':'compare','top':'top','profile':'profile','promo':'promo','support':'support','subscribe':'sub','invite':'ref','app':'app'}
@dp.message(Command(*CMDACT))
async def cmd(m):
    p=m.text.split(maxsplit=1);await do(CMDACT[p[0][1:].split('@')[0].lower()],m,m.from_user.id,p[1] if len(p)>1 else '')

# ---- payments
def activate(i,plan):
    u=db.get(i);u['until']=max(time.time(),u.get('until',0))+TARIFF[plan][0]*86400;u['warned']=False;u['paid']=u.get('paid',0)+TARIFF[plan][1];u.setdefault('pays',[]).append([time.time(),TARIFF[plan][1]])
    r=u.pop('ref',0)
    if r: u['until']+=3*86400;x=db.get(r);x['until']=max(time.time(),x.get('until',0))+3*86400;db.put(r,x)
    db.put(i,u)
@dp.callback_query(F.data.startswith('buy:'))
async def buy(c,bot:Bot):
    i=c.from_user.id;u=db.get(i);u.update(plan=c.data[4:],state='pay');db.put(i,u);l=L(u);d,s=TARIFF[u['plan']]
    if PROV: await bot.send_invoice(chat_id=i,title=tx(l,'sub'),description=f"{d} {tx(l,'day')}",payload=u['plan'],provider_token=PROV,currency='UZS',prices=[LabeledPrice(label=tx(l,'sub'),amount=s*100)])
    else:
        P=db.get(-6);used={x['amt'] for k,x in P.items() if str(i)!=k};amt=next(s+n for n in random.sample(range(11,100),89) if s+n not in used)
        P[str(i)]={'plan':u['plan'],'amt':amt,'buy':time.time(),'rec':None};db.put(-6,P)
        await c.message.answer(tx(l,'pay',sum=f"{amt:,}",card=CARD))
    await c.answer()
@dp.pre_checkout_query()
async def pre(q): await q.answer(ok=True)
@dp.message(F.successful_payment)
async def paid(m):
    activate(m.from_user.id,m.successful_payment.invoice_payload);await m.answer(tx(L(db.get(m.from_user.id)),'ok'))
@dp.message(F.photo)
async def receipt(m,bot:Bot):
    u=db.get(m.from_user.id)
    if u.get('state')!='pay' or PROV: return
    seen=db.get(-5).get('ids',[]);fu=m.photo[-1].file_unique_id
    if fu in seen:
        await bot.send_message(ADMIN,f"⚠️ Duplicate receipt image from {m.from_user.full_name} ({m.from_user.id}) — rejected automatically",parse_mode=None)
        return await m.answer(tx(L(u),'dup'))
    db.put(-5,{'ids':(seen+[fu])[-500:]})
    P=db.get(-6);p=P.get(str(m.from_user.id)) or {'plan':u['plan'],'amt':TARIFF[u['plan']][1],'buy':time.time()};p['rec']=time.time();P[str(m.from_user.id)]=p;db.put(-6,P)
    u['state']='';db.put(m.from_user.id,u);x=f"{m.from_user.id}:{u['plan']}"
    await bot.send_photo(ADMIN,m.photo[-1].file_id,caption=f"{m.from_user.full_name} · {m.from_user.id} · {u['plan']}\nExpected exact amount: {p['amt']:,} so'm",reply_markup=kb([[('✅','ok:'+x),('❌','no:'+x)]]))
    await m.answer(tx(L(u),'wait'))
@dp.callback_query(F.data.startswith(('ok:','no:')),F.from_user.id==ADMIN)
async def decide(c,bot:Bot):
    a,i,p=c.data.split(':');i=int(i);await c.message.edit_reply_markup(reply_markup=None)
    P=db.get(-6);P.pop(str(i),None);db.put(-6,P)
    if a=='ok': activate(i,p)
    await bot.send_message(i,tx(L(db.get(i)),a));await c.answer()

# ---- admin
def adm(): return kb([[('📊 Stats','adm:stats'),('💶 Revenue','adm:revenue')],[('👥 Users','adm:users'),('🔎 Search','adm:search')],[('📣 Broadcast all','adm:bc_all'),('📣 Subscribers','adm:bc_sub')],[('🏪 Stores','adm:stores'),('⭐ Top recipes','adm:top')],[('💲 Paste prices','adm:prices'),('⏳ Pending receipts','adm:pending')],[('🧪 Test translation','adm:ttest')],[('🌐 Translate all recipes (AI)','adm:trans')]])
def ucard(i):
    u=db.get(i);d=int((u.get('until',0)-time.time())/86400)+1
    return (f"{u.get('name','?')} · {i}\n{u.get('lang','?')} · {'ACTIVE '+str(d)+' days' if active(u) else 'not active'} · paid {u.get('paid',0):,}",
      kb([[('+7 days',f'adm:ext:{i}:7'),('+30 days',f'adm:ext:{i}:30')],[('⛔ Revoke',f'adm:rev:{i}')]]))
@dp.message(Command('admin'),F.from_user.id==ADMIN)
async def admin(m): await m.answer('Admin panel',reply_markup=adm())
@dp.callback_query(F.data.startswith('adm:'),F.from_user.id==ADMIN)
async def admcb(c):
    p=c.data[4:].split(':');k=p[0];U=db.users();await c.answer();now=time.time()
    if k=='user': t,b=ucard(int(p[1]));return await c.message.answer(t,reply_markup=b)
    if k in('ext','rev'):
        i=int(p[1]);u=db.get(i)
        u['until']=max(now,u.get('until',0))+int(p[2])*86400 if k=='ext' else 0;db.put(i,u);t,b=ucard(i);return await c.message.edit_text('✔ '+t,reply_markup=b)
    if k=='users': return await c.message.answer('Latest users:',reply_markup=kb([[(f"{u.get('name','?')[:18]} · {'✅' if active(u) else '–'}",f'adm:user:{i}')] for i,u in U[-12:]]))
    if k=='search': a=db.get(ADMIN);a['state']='adm_search';db.put(ADMIN,a);return await c.message.answer('ID or name:')
    if k=='revenue':
        P=[x for _,u in U for x in u.get('pays',[])];f=lambda d:sum(a for t,a in P if now-t<d*86400)
        return await c.message.answer(f"Today: {f(1):,}\n7 days: {f(7):,}\n30 days: {f(30):,}\nAll recorded: {sum(a for _,a in P):,}\nPayments: {len(P)}")
    if k=='stats': s=f"Users: {len(U)}\nActive: {sum(active(u) for _,u in U)}\nTrial not converted: {sum(1 for _,u in U if u.get('trial') and not active(u) and not u.get('paid'))}"
    elif k=='prices':
        a=db.get(ADMIN);a['state']='prices_in';db.put(ADMIN,a)
        await c.message.answer('Copy the list below, write the price after each name, and send it back as one message. Lines you leave empty are skipped.')
        s=core.price_template()
        for j in range(0,len(s),3800): await c.message.answer(s[j:j+3800],parse_mode=None)
        return
    elif k=='pending':
        P=db.get(-6);rows=[(n,x) for n,x in P.items() if x.get('rec')]
        s='\n'.join(f"{db.get(int(n)).get('name','?')} · {n} · {x['amt']:,} · waiting {int((time.time()-x['rec'])/60)} min" for n,x in rows) or 'No receipts waiting.'
    elif k=='ttest':
        await c.message.answer('Testing…');s=await asyncio.get_running_loop().run_in_executor(None,trans.diagnose);await c.message.answer(s,parse_mode=None);return
    elif k=='trans':
        if not (os.getenv('GEMINI_API_KEY') or os.getenv('ANTHROPIC_API_KEY')): s='Add GEMINI_API_KEY (free) or ANTHROPIC_API_KEY in Render > Environment first.'
        else: asyncio.create_task(run_trans(c.bot));s='Translation started (Gemini free: about 30-40 minutes; it keeps going if limits slow it down). I will message you when it finishes.'
    elif k=='stores': st=db.get(0);s='\n'.join(f"{n}: {len(p)} prices" for n,p in st.items() if isinstance(p,dict)) or 'No stores yet.'
    elif k=='top': f=db.get(-1);o=sorted(f.items(),key=lambda x:x[1][1]-x[1][0]);s='\n'.join(f"{core.R[int(r)-1]['title'][:40]} 👍{v[0]} 👎{v[1]}" for r,v in o[:5]+o[-5:]) or '-'
    else: a=db.get(ADMIN);a['state']=k;db.put(ADMIN,a);s='Send the message text now.'
    await c.message.answer(s)
@dp.message(Command('grant'),F.from_user.id==ADMIN)
async def grant(m):
    try: i,d=map(int,m.text.split()[1:3])
    except ValueError: return await m.answer('/grant user_id days')
    u=db.get(i);u['until']=max(time.time(),u.get('until',0))+d*86400;db.put(i,u);await m.answer('OK')
@dp.message(Command('revoke'),F.from_user.id==ADMIN)
async def revoke(m):
    try: i=int(m.text.split()[1])
    except (ValueError,IndexError): return await m.answer('/revoke user_id')
    u=db.get(i);u['until']=0;db.put(i,u);await m.answer('OK')
@dp.message(Command('prices'),F.from_user.id==ADMIN)
async def prices(m): await m.answer_document(BufferedInputFile(core.price_csv({}),'store.csv'),caption='Fill price_per_kg (so\'m), rename file to the store name (korzinka.csv, makro.csv...) and send it back. The cheapest store is used for each product.')
@dp.message(Command('delstore'),F.from_user.id==ADMIN)
async def delstore(m):
    s=db.get(0);s.pop(m.text.split()[-1],None);db.put(0,s);await m.answer('OK')
@dp.message(F.document,F.from_user.id==ADMIN)
async def upload(m,bot:Bot):
    try:
        p=core.read_csv((await bot.download(m.document)).read());s=db.get(0)
        if s and not all(isinstance(v,dict) for v in s.values()): s={'default':s}
        s[os.path.splitext(m.document.file_name)[0]]=p;db.put(0,s);await m.answer(f'OK {m.document.file_name}: {len(p)}/{len(core.G)}')
    except Exception as e: await m.answer(f'CSV error: {e}')

@dp.message(Command('translate'),F.from_user.id==ADMIN)
async def translate_all(m,bot:Bot):
    if not trans.available(): return await m.answer('Add GEMINI_API_KEY (free) or ANTHROPIC_API_KEY in Render > Environment first.')
    if trans._running.locked(): return await m.answer(f'Already running: {trans._done()}/{len(core.R)} translated.')
    asyncio.create_task(run_trans(bot));await m.answer(f'Translation started: {trans._done()}/{len(core.R)} done. Send /translate again to see progress.')
@dp.message(Command('testtranslate'),F.from_user.id==ADMIN)
async def testtranslate(m):
    await m.answer('Testing…');await m.answer(await asyncio.get_running_loop().run_in_executor(None,trans.diagnose),parse_mode=None)
@dp.message(Command('setprices'),F.from_user.id==ADMIN)
async def setprices(m):
    a=db.get(ADMIN);a['state']='prices_in';db.put(ADMIN,a)
    await m.answer('Send prices as lines, e.g.:\nмагазин: korzinka\nкурица 39990\nяйца 18000 за 10 шт\nрис 17000\n(/admin → 💲 Paste prices gives the full list to fill in)',parse_mode=None)
@dp.message(Command('newpromo'),F.from_user.id==ADMIN)
async def newpromo(m):
    try: c,d,n=m.text.split()[1:4];P=db.get(-3);P[c.upper()]={'d':int(d),'max':int(n),'used':0};db.put(-3,P);await m.answer('OK')
    except ValueError: await m.answer('/newpromo CODE DAYS MAX_USES')
@dp.message(Command('say'),F.from_user.id==ADMIN)
async def say(m,bot:Bot):
    p=m.text.split(maxsplit=2)
    if len(p)<3: return await m.answer('/say user_id text')
    await bot.send_message(int(p[1]),p[2],parse_mode=None);await m.answer('Sent')
async def run_trans(bot):
    r=await asyncio.get_running_loop().run_in_executor(None,trans.run)
    await bot.send_message(ADMIN,f'Translated {r[0]}/{len(core.R)}, failed {r[1]}. Press the button again to retry failed ones.')
@dp.message(F.text)
async def text(m,bot:Bot):
    i=m.from_user.id;u=db.get(i);l=L(u);s=m.text;st=u.get('state','')
    if u.get('name')!=m.from_user.full_name: u['name']=m.from_user.full_name;db.put(i,u)
    if i==ADMIN and st.startswith('bc_'):
        u['state']='';db.put(i,u);n=0
        for j,x in db.users():
            if st=='bc_all' or active(x):
                try: await bot.send_message(j,s,parse_mode=None);n+=1
                except Exception: pass
                await asyncio.sleep(.05)
        return await m.answer(f'Sent: {n}')
    if i==ADMIN and st=='prices_in':
        store,pr,bad=core.parse_prices(s)
        if not pr: return await m.answer('No prices recognised. Write one product per line, for example: курица 39990',parse_mode=None)
        u['state']='';db.put(i,u);S=db.get(0)
        if S and not all(isinstance(v,dict) for v in S.values()): S={'default':S}
        S.setdefault(store,{}).update(pr);db.put(0,S)
        miss=[g[2].split('/')[0] for g in core.G if g[1] not in S[store]]
        return await m.answer(f"Saved {len(pr)} prices to «{store}» (total {len(S[store])}/{len(core.G)}).\nNot recognised: {len(bad)}"+(': '+'; '.join(bad[:6]) if bad else '')+f"\nStill without price: {', '.join(miss[:25])}"+('…' if len(miss)>25 else ''),parse_mode=None)
    if i==ADMIN and st=='adm_search':
        u['state']='';db.put(i,u);f=[(j,x) for j,x in db.users() if s.strip()==str(j) or s.lower() in x.get('name','').lower()][:8]
        return await m.answer('Found:' if f else 'Nobody found.',reply_markup=kb([[(f"{x.get('name','?')[:20]} · {j}",f'adm:user:{j}')] for j,x in f]))
    act=next((a for a in ACTS if s in(tx('uz',a),tx('ru',a))),None)
    if act:
        if st: u['state']='';db.put(i,u)
        return await do(act,m,i)
    if st in('h','kg','tg'): return await numeric(m,i,u,st,s)
    if st=='budget':
        n=''.join(filter(str.isdigit,s))
        if n: u['state']='';db.put(i,u);return await send_menu(m,i,budget=int(n))
    if st=='pantry':
        have=parse_products(s)
        if have: u['state']='';db.put(i,u);return await send_menu(m,i,pantry=have)
        return await m.answer(tx(l,'unknown'))
    if st=='excl':
        x=parse_products(s)
        if not x and s.strip()!='-': return await m.answer(tx(l,'unknown'))
        u.update(excl=x,state='');db.put(i,u);return await m.answer(tx(l,'saved')+' '+(', '.join(core.NAME[k][l] for k in x) or '-'))
    if st in('search','promo','support'): u['state']='';db.put(i,u);return await do(st,m,i,s)
    if not done(u): return await onboard(m,i)

async def remind(bot):
    while True:
        h=time.gmtime(time.time()+5*3600);today=svc.today();wk=time.strftime('%Y-%m-%d',time.gmtime(time.time()+5*3600-7*86400))
        for i,u in db.users():
            try:
                l=L(u)
                if i==ADMIN:
                    z=db.get(-8)
                    if z and not z.get('sent'): z['sent']=True;db.put(-8,z);await bot.send_message(ADMIN,'⚠️ A user opened a recipe in Uzbek but it could not be translated: '+str(z.get('err'))[:500]+'\nSend /testtranslate for details.',parse_mode=None)
                    P=db.get(-6);old=[n for n,x in P.items() if x.get('rec') and time.time()-x['rec']>3*3600 and not x.get('nag')]
                    if old:
                        for n in old: P[n]['nag']=1
                        db.put(-6,P);await bot.send_message(ADMIN,f"⏰ {len(old)} payment receipt(s) have been waiting more than 3 hours (/admin → Pending receipts)",parse_mode=None)
                if not u.get('warned') and 0<u.get('until',0)-time.time()<86400: await bot.send_message(i,tx(l,'end'));u['warned']=True;db.put(i,u)
                if not(active(u) and u.get('week') and not u.get('mute') and done(u)): continue
                if h.tm_hour==8 and u.get('sent')!=today:
                    ids,f=u['week'][svc.day_idx(u)];await bot.send_message(i,tx(l,'morning')+'\n'+'\n'.join('• '+html.escape(title(core.R[x-1],l)) for x in ids));u['sent']=today;db.put(i,u)
                if h.tm_hour==19 and u.get('eve')!=today:
                    if h.tm_wday==6:
                        wl=[w for w in u.get('wl',[]) if time.time()-w[0]<8*86400];ch=f"{wl[-1][1]-wl[0][1]:+.1f} kg" if len(wl)>1 else '—'
                        x=tx(l,'rep',c=len([d for d in u.get('ci',[]) if d>wk]),s=u.get('streak',0),w=ch)
                    else: x=tx(l,'eve')+'\n'+'\n'.join('• '+html.escape(title(core.R[j-1],l)) for j in u['week'][(svc.day_idx(u)+1)%len(u['week'])][0])
                    await bot.send_message(i,x);u['eve']=today;db.put(i,u)
            except Exception: pass
        await asyncio.sleep(600)
async def weekly_prices():
    import prices_fetch
    while os.path.exists('sources.json'):
        z=db.get(-2)
        if time.time()-z.get('t',0)>6*86400:
            r=await asyncio.get_running_loop().run_in_executor(None,prices_fetch.run);db.put(-2,{'t':time.time()})
            try: await Bot(TOKEN).send_message(ADMIN,f'Prices updated: {r[0]} ok, {r[1]} skipped')
            except Exception: pass
        await asyncio.sleep(3600)
async def run():
    bot=Bot(TOKEN,default=DefaultBotProperties(parse_mode='HTML'));core.apply_uz(db.get(-4))
    try:
        for lc,ix in(('uz',0),('ru',1)): await bot.set_my_commands([BotCommand(command=k,description=v[ix]) for k,v in CMD.items()],language_code=lc)
        await bot.set_my_commands([BotCommand(command=k,description=v[1]) for k,v in CMD.items()])
    except Exception as e: print('commands error',e)
    port=int(os.getenv('PORT',8080));r=web.AppRunner(A:=webapp.make(TOKEN));A['uname']=(await bot.me()).username;await r.setup();await web.TCPSite(r,'0.0.0.0',port).start()
    mp=core.missing_photos()
    if mp:
        try: await bot.send_message(ADMIN,f'⚠️ {len(mp)} recipe photos are missing in the food folder (pages {mp[0]}–{mp[-1]}). Copy food_new_photos.zip into it, then push.',parse_mode=None)
        except Exception: pass
    if trans.available(): asyncio.get_running_loop().run_in_executor(None,trans.titles)
    asyncio.create_task(remind(bot));asyncio.create_task(weekly_prices());await dp.start_polling(bot)
if __name__=='__main__': asyncio.run(run())
