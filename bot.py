import asyncio,os,time,html
from urllib.parse import quote
from aiogram import Bot,Dispatcher,F
from aiogram.client.default import DefaultBotProperties
from aiogram.types import *
from aiogram.filters import Command,CommandStart
from aiohttp import web
import core,db,svc,web as webapp
TOKEN=os.environ['BOT_TOKEN'];ADMIN=int(os.environ['ADMIN_ID']);CARD=os.getenv('CARD','0000 0000 0000 0000')
BASE=os.getenv('BASE_URL','').rstrip('/');PROV=os.getenv('PROVIDER_TOKEN','')
TARIFF={'week':(7,int(os.getenv('WEEK_PRICE',29000))),'month':(30,int(os.getenv('MONTH_PRICE',89000)))}
dp=Dispatcher();active=svc.active
T={'uz':dict(hi='Salom! Maqsadingizni tanlang:',lose='Ozish',gain='Vazn olish',keep='Saqlash',kg='Vazningiz necha kg?',
 menu='📅 Haftalik menyu',budget='💰 Byudjet bo‘yicha',pantry='🥕 Uydagi mahsulotlar',excl='🚫 Yemaydiganlarim',sub='⭐ Obuna',prep='🍱 Haftalik tayyorlov',weight='⚖️ Vazn kiritish',more='👥 Do‘st taklifi',app='📱 Ilova',
 askb='Bir haftalik byudjet (so‘m)?',askp='Uyda bor mahsulotlarni vergul bilan yozing:',aske='Allergiya yoki yoqtirmaydigan mahsulotlarni yozing (yo‘q bo‘lsa: -). Bot faqat tanigan mahsulotlarini saqlaydi, ro‘yxatni tekshiring.',askw='Bugungi vazningiz (kg)?',
 saved='Saqlandi',day='kun',total='Ishlatiladigan mahsulot narxi (taxminan)',shop='🛒 Xarid ro‘yxati',noprice='Narxlar hali kiritilmagan, byudjet rejimi ishlamaydi.',
 over='⚠️ Bu byudjetga sig‘madi. Eng arzon variant:',none='Cheklovlar bilan yetarli retsept topilmadi.',unknown='Tanilmadi. Masalan: tuxum, guruch, tovuq',
 pay='{sum} so‘m ni kartaga o‘tkazing: <code>{card}</code>\nSo‘ng chek rasmini yuboring.',wait='Chek adminga yuborildi.',ok='✅ Obuna faollashdi',no='❌ To‘lov tasdiqlanmadi',need='Obuna kerak. Bepul sinov: 1 kun.',
 end='Obunangiz 1 kundan keyin tugaydi.',note='Bu shifokor maslahati emas. Kasallik, homiladorlik yoki allergiya bo‘lsa, mutaxassisga murojaat qiling. Tarkibni har doim tekshiring.',
 limit='Bugungi limit tugadi, ertaga davom eting.',active='Obuna faol, qoldi',inactive='Obuna faol emas',swap='🔄',morning='Bugungi menyu:',
 wsaved='Vazn saqlandi.',wup='Natija sekin, kaloriya {n:+d} ga o‘zgartirildi.',ref='Do‘stingizga havolani yuboring. U to‘lov qilsa, ikkalangizga 3 kun sovg‘a:\n{link}',thanks='Rahmat!',eve='Ertaga:',wn='Bu hafta vazningizni kiriting: ⚖️',cook='🍱 Yakshanba kuni pishiring:',por='porsiya',frz='Muzlatgichda 3 kundan ortiq saqlamang: 4–7-kunlar porsiyalarini muzlating.',share='📤 Ulashish',srch='Foydalanuvchi ID yoki ismini yozing:'),
'ru':dict(hi='Здравствуйте! Выберите цель:',lose='Похудеть',gain='Набрать',keep='Поддерживать',kg='Ваш вес в кг?',
 menu='📅 Меню на неделю',budget='💰 По бюджету',pantry='🥕 Из моих продуктов',excl='🚫 Не ем',sub='⭐ Подписка',prep='🍱 Заготовки на неделю',weight='⚖️ Записать вес',more='👥 Пригласить друга',app='📱 Приложение',
 askb='Бюджет на неделю (сум)?',askp='Напишите через запятую, что есть дома:',aske='Напишите аллергены и нелюбимые продукты (нет: -). Бот сохранит только распознанные, проверьте список.',askw='Ваш вес сегодня (кг)?',
 saved='Сохранено',day='день',total='Стоимость используемых продуктов (примерно)',shop='🛒 Список покупок',noprice='Цены ещё не заполнены, режим бюджета пока не работает.',
 over='⚠️ В бюджет не уложиться. Самый дешёвый вариант:',none='С такими ограничениями рецептов не хватает.',unknown='Не распознано. Например: яйца, рис, курица',
 pay='Переведите {sum} сум на карту: <code>{card}</code>\nЗатем пришлите фото чека.',wait='Чек отправлен администратору.',ok='✅ Подписка активна',no='❌ Оплата не подтверждена',need='Нужна подписка. Бесплатно: 1 день.',
 end='Подписка заканчивается через 1 день.',note='Это не медицинская консультация. При болезнях, беременности или аллергии обратитесь к врачу. Всегда проверяйте состав.',
 limit='Дневной лимит исчерпан, продолжите завтра.',active='Подписка активна, осталось',inactive='Подписка не активна',swap='🔄',morning='Меню на сегодня:',
 wsaved='Вес сохранён.',wup='Результат медленный, калории изменены на {n:+d}.',ref='Отправьте ссылку другу. Когда он оплатит, вам обоим +3 дня:\n{link}',thanks='Спасибо!',eve='Завтра:',wn='Запишите вес на этой неделе: ⚖️',cook='🍱 Приготовьте в воскресенье:',por='порц.',frz='Не храните готовое в холодильнике дольше 3 дней: порции на 4–7 дни заморозьте.',share='📤 Поделиться',srch='Введите ID или имя пользователя:')}
ACTS=('menu','budget','prep','pantry','excl','weight','sub','more','app')
UZ={g[1].split()[0].split('/')[0]:g[1] for g in core.G}
def kb(rows): return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=a,callback_data=b) for a,b in r] for r in rows])
def main(t):
    k=[[KeyboardButton(text=t[a]),KeyboardButton(text=t[b])] for a,b in (('menu','budget'),('prep','pantry'),('excl','weight'),('sub','more'))]
    if BASE: k.append([KeyboardButton(text=t['app'])])
    return ReplyKeyboardMarkup(resize_keyboard=True,keyboard=k)
def parse_products(s):
    out=set()
    for w in s.lower().split(','):
        w=w.strip().replace("'",'‘');g=core.key(w)
        k=g[1] if g else next((v for p,v in UZ.items() if w.startswith(p)),None)
        if k: out.add(k)
    return list(out)
def title(r,l): return r.get('title_uz') if l=='uz' and r.get('title_uz') else r['title']
def L(i): return db.get(i).get('lang','ru')

@dp.message(CommandStart())
async def start(m,bot:Bot):
    i=m.from_user.id;u=db.get(i);p=(m.text.split()+[''])[1]
    if not u and p.startswith('ref') and p[3:].isdigit() and int(p[3:])!=i: u['ref']=int(p[3:]);db.put(i,u)
    await m.answer('Tilni tanlang / Выберите язык',reply_markup=kb([[('O‘zbek','l:uz'),('Русский','l:ru')]]))
    if BASE:
        try: await bot.set_chat_menu_button(i,MenuButtonWebApp(text='App',web_app=WebAppInfo(url=BASE+'/app')))
        except Exception as e: print('menu button error',e)
    if u.get('kg'): await m.answer('👇',reply_markup=main(T[u.get('lang','ru')]))
@dp.callback_query(F.data.startswith(('l:','g:')))
async def pick(c):
    i=c.from_user.id;u=db.get(i);k,v=c.data.split(':')
    if k=='l': u['lang']=v;t=T[v];await c.message.answer(t['hi'],reply_markup=kb([[(t[g],'g:'+g) for g in ('lose','keep','gain')]]))
    else: u.update(goal=v,state='kg');await c.message.answer(T[u.get('lang','ru')]['kg'])
    db.put(i,u);await c.answer()
    if k=='l' and u.get('kg'): await c.message.answer('👇',reply_markup=main(T[v]))

async def send_menu(m,i,budget=None,pantry=None,prep=False):
    l=L(i);t=T[l];st,total=svc.build(i,budget,pantry,prep);u=db.get(i)
    if st=='profile': return await m.answer(T['uz']['hi']+'\n'+T['ru']['hi'],reply_markup=kb([[('/start','l:'+l)]]))
    if st=='pay': return await subscribe(m,t,u)
    if st in('noprice','none'): return await m.answer(t[st])
    if st=='over': await m.answer(t['over'])
    await show_day(m,u,0)
    if u.get('prep'): await m.answer(svc.prep_text(u,l,t))
    if budget and active(u): await m.answer(f"{t['total']}: {total:,.0f}")
async def show_day(m,u,n,edit=False):
    l=u.get('lang','ru');t=T[l];ids,f=u['week'][n];rs=[core.R[x-1] for x in ids]
    text=f"<b>{n+1}-{t['day']}</b> · ≈{sum(r['kcal'] for r in rs)*f:.0f} kcal · ×{f}\n"+''.join(f"\n• {html.escape(title(r,l))} ({r['kcal']*f:.0f})" for r in rs)
    rows=[[(title(r,l)[:34],f"r:{r['id']}:{n}"),(t['swap'],f"s:{r['id']}:{n}")] for r in rs]+[[(str(d+1),f'd:{d}') for d in range(len(u['week']))],[(t['shop'],'shop')]]
    if edit: await m.edit_text(text,reply_markup=kb(rows))
    else: await m.answer(text,reply_markup=kb(rows),protect_content=True)
async def shop_text(u):
    l=u.get('lang','ru');g,tot=svc.shop(u,l)
    s='\n\n'.join(e+'\n'+'\n'.join(f"• {n}: {w} g"+(f" · ≈{c:,}"+(f" ({st})" if st else '') if c else '') for n,w,c,st in a) for e,a in g.items())
    return (s+f"\n\n≈ {tot:,.0f}") if tot else s or '✓'
@dp.callback_query(F.data.startswith(('d:','r:','s:','f:','shop')))
async def view(c):
    i=c.from_user.id;u=db.get(i);l=u.get('lang','ru');t=T[l];m=c.message;p=c.data.split(':');await c.answer()
    if p[0]=='f':
        s=db.get(-1);v=s.setdefault(p[1],[0,0]);v[int(p[2])]+=1;db.put(-1,s);return await m.edit_reply_markup(reply_markup=None)
    if not u.get('week'): return
    if p[0]=='d': return await show_day(m,u,min(int(p[1]),len(u['week'])-1),edit=True)
    if p[0]=='shop':
        x=await shop_text(u);bn=(await c.bot.me()).username
        return await m.answer(x,reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t['share'],url='https://t.me/share/url?url='+quote('https://t.me/'+bn)+'&text='+quote(x[:1500]))]]))
    if p[0]=='s':
        n=int(p[2]);ids=u['week'][n][0];rid=int(p[1])
        if not active(u) or rid not in ids: return await subscribe(m,t,u) if not active(u) else None
        ids[ids.index(rid)]=core.swap(rid,ids,u.get('excl',[]));db.put(i,u);return await show_day(m,u,n,edit=True)
    if not active(u) and int(p[1]) not in u['week'][0][0]: return await subscribe(m,t,u)
    n=u.get('views',{});d=time.strftime('%Y%m%d')
    if n.get('d')!=d: n={'d':d,'n':0}
    if n['n']>=40: return await m.answer(t['limit'])
    n['n']+=1;u['views']=n;db.put(i,u)
    r=core.R[int(p[1])-1];b=r['bju'] or ['?']*3;uz=l=='uz' and r.get('steps_uz')
    cap=f"<b>{html.escape(title(r,l))}</b>\n🔥 {r['kcal']} kcal · 🥩 {b[0]} g · 🧈 {b[1]} g · 🍚 {b[2]} g"
    await m.answer_photo(BufferedInputFile(core.watermark(f"food/{r['page']}.jpg",i),'meal.jpg'),caption=cap,protect_content=True)
    ing=r['ing_uz'] if uz else r['ing'];st=r['steps_uz'] if uz else r['steps']
    await m.answer(html.escape(('\n'.join('• '+x for x in ing)+'\n\n'+st)[:4000]),protect_content=True,reply_markup=kb([[('👍',f"f:{r['id']}:0"),('👎',f"f:{r['id']}:1")]]))

async def subscribe(m,t,u=None):
    u=u or db.get(m.chat.id);days=int((u.get('until',0)-time.time())/86400)+1
    st=f"{t['active']}: {days} {t['day']}" if active(u) else t['inactive']
    await m.answer(f"⭐ {st}\n\n{t['need']}",reply_markup=kb([[(f"{d} {t['day']} · {s:,} so'm",'buy:'+k)] for k,(d,s) in TARIFF.items()]))
def activate(i,plan):
    u=db.get(i);u['until']=max(time.time(),u.get('until',0))+TARIFF[plan][0]*86400;u['paid']=u.get('paid',0)+TARIFF[plan][1];u.setdefault('pays',[]).append([time.time(),TARIFF[plan][1]]);u['warned']=False
    r=u.pop('ref',0)
    if r: u['until']+=3*86400;x=db.get(r);x['until']=max(time.time(),x.get('until',0))+3*86400;db.put(r,x)
    db.put(i,u);return r
@dp.callback_query(F.data.startswith('buy:'))
async def buy(c,bot:Bot):
    i=c.from_user.id;u=db.get(i);u.update(plan=c.data[4:],state='pay');db.put(i,u);t=T[u.get('lang','ru')];d,s=TARIFF[u['plan']]
    if PROV: await bot.send_invoice(i,t['sub'],f"{d} {t['day']}",u['plan'],PROV,'UZS',[LabeledPrice(label=t['sub'],amount=s*100)])
    else: await c.message.answer(t['pay'].format(sum=f"{s:,}",card=CARD))
    await c.answer()
@dp.pre_checkout_query()
async def pre(q): await q.answer(ok=True)
@dp.message(F.successful_payment)
async def paid(m):
    activate(m.from_user.id,m.successful_payment.invoice_payload);await m.answer(T[L(m.from_user.id)]['ok'])
@dp.message(F.photo)
async def receipt(m,bot:Bot):
    u=db.get(m.from_user.id)
    if u.get('state')!='pay' or PROV: return
    u['state']='';db.put(m.from_user.id,u);x=f"{m.from_user.id}:{u['plan']}"
    await bot.send_photo(ADMIN,m.photo[-1].file_id,caption=f"{m.from_user.full_name} · {m.from_user.id} · {u['plan']} · {TARIFF[u['plan']][1]:,}",reply_markup=kb([[('✅','ok:'+x),('❌','no:'+x)]]))
    await m.answer(T[u.get('lang','ru')]['wait'])
@dp.callback_query(F.data.startswith(('ok:','no:')),F.from_user.id==ADMIN)
async def decide(c,bot:Bot):
    a,i,p=c.data.split(':');i=int(i);await c.message.edit_reply_markup(reply_markup=None)
    if a=='ok': activate(i,p)
    await bot.send_message(i,T[L(i)][a]);await c.answer()

# ---- admin
def adm(): return kb([[('📊 Stats','adm:stats'),('💶 Revenue','adm:revenue')],[('👥 Users','adm:users'),('🔎 Search','adm:search')],[('📣 Broadcast all','adm:bc_all'),('📣 Subscribers','adm:bc_sub')],[('🏪 Stores','adm:stores'),('⭐ Top recipes','adm:top')]])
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

@dp.message(F.text)
async def text(m,bot:Bot):
    i=m.from_user.id;u=db.get(i);l=u.get('lang','ru');t=T[l];s=m.text;st=u.get('state','')
    if u.get('name')!=m.from_user.full_name: u['name']=m.from_user.full_name;db.put(i,u)
    if i==ADMIN and st.startswith('bc_'):
        u['state']='';db.put(i,u);n=0
        for j,x in db.users():
            if st=='bc_all' or active(x):
                try: await bot.send_message(j,s,parse_mode=None);n+=1
                except Exception: pass
                await asyncio.sleep(.05)
        return await m.answer(f'Sent: {n}')
    if i==ADMIN and st=='adm_search':
        u['state']='';db.put(i,u);f=[(j,x) for j,x in db.users() if s.strip()==str(j) or s.lower() in x.get('name','').lower()][:8]
        return await m.answer('Found:' if f else 'Nobody found.',reply_markup=kb([[(f"{x.get('name','?')[:20]} · {j}",f'adm:user:{j}')] for j,x in f]))
    act=next((k for x in T.values() for k in ACTS if x[k]==s),None)
    if act:
        u['state']=act if act in ('budget','pantry','excl','weight') else '';db.put(i,u)
        if act=='menu': return await send_menu(m,i)
        if act=='prep': return await send_menu(m,i,prep=True)
        if act=='sub': return await subscribe(m,t,u)
        if act=='app':
            if not BASE: return await m.answer('BASE_URL is not set')
            return await m.answer(t['app'],reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t['app'],web_app=WebAppInfo(url=BASE+'/app'))]]))
        if act=='more': return await m.answer(t['ref'].format(link=f"https://t.me/{(await bot.me()).username}?start=ref{i}"))
        return await m.answer(t[{'budget':'askb','pantry':'askp','excl':'aske','weight':'askw'}[act]])
    if st in('kg','weight'):
        try: kg=float(s.replace(',','.'));assert 35<=kg<=250
        except (ValueError,AssertionError): return await m.answer(t['kg'])
        wl=u.setdefault('wl',[]);wl.append([time.time(),kg]);u.update(kg=kg,state='')
        old=[w for w in wl if time.time()-w[0]>=13*86400]
        if st=='weight' and old and u.get('goal')!='keep':
            diff=kg-old[-1][1];n=0
            if u['goal']=='lose' and diff>-0.2 and u.get('adj',0)>-300: n=-100
            if u['goal']=='gain' and diff<0.2 and u.get('adj',0)<300: n=150
            if n: u['adj']=u.get('adj',0)+n;await m.answer(t['wup'].format(n=n))
        db.put(i,u)
        if st=='weight': return await m.answer(t['wsaved'])
        return await m.answer(f"≈{core.target(u['goal'],kg)} kcal\n\n{t['note']}",reply_markup=main(t))
    if st=='budget':
        n=''.join(filter(str.isdigit,s))
        if n: u['state']='';db.put(i,u);return await send_menu(m,i,budget=int(n))
    if st=='pantry':
        have=parse_products(s)
        if have: u['state']='';db.put(i,u);return await send_menu(m,i,pantry=have)
        return await m.answer(t['unknown'])
    if st=='excl':
        x=parse_products(s)
        if not x and s.strip()!='-': return await m.answer(t['unknown'])
        u.update(excl=x,state='');db.put(i,u)
        return await m.answer(t['saved']+': '+(', '.join(core.NAME[k][l] for k in x) or '-'))

async def remind(bot):
    while True:
        h=time.gmtime(time.time()+5*3600);today=time.strftime('%Y%m%d',h)
        for i,u in db.users():
            try:
                if not u.get('warned') and 0<u.get('until',0)-time.time()<86400:
                    await bot.send_message(i,T[u.get('lang','ru')]['end']);u['warned']=True;db.put(i,u)
                if h.tm_hour==8 and active(u) and u.get('week') and u.get('sent')!=today and not u.get('mute'):
                    d=int((time.time()-time.mktime(time.strptime(u['wk'],'%Y-%m-%d')))//86400)%len(u['week'])
                    l=u.get('lang','ru');ids,f=u['week'][d]
                    await bot.send_message(i,T[l]['morning']+'\n'+'\n'.join('• '+html.escape(title(core.R[x-1],l)) for x in ids));u['sent']=today;db.put(i,u)
                if h.tm_hour==19 and active(u) and u.get('week') and u.get('eve')!=today and not u.get('mute'):
                    l=u.get('lang','ru');n=(int((time.time()-time.mktime(time.strptime(u['wk'],'%Y-%m-%d')))//86400)+1)%len(u['week'])
                    x=T[l]['wn'] if h.tm_wday==6 else T[l]['eve']+'\n'+'\n'.join('• '+html.escape(title(core.R[j-1],l)) for j in u['week'][n][0])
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
    bot=Bot(TOKEN,default=DefaultBotProperties(parse_mode='HTML'))
    port=int(os.getenv('PORT',8080));r=web.AppRunner(webapp.make(TOKEN));await r.setup();await web.TCPSite(r,'0.0.0.0',port).start()
    asyncio.create_task(remind(bot));asyncio.create_task(weekly_prices());await dp.start_polling(bot)
if __name__=='__main__': asyncio.run(run())
