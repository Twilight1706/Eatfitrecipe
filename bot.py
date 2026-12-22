import asyncio,os,time,html
from aiogram import Bot,Dispatcher,F
from aiogram.types import *
from aiogram.filters import Command
import core,db
TOKEN=os.environ['BOT_TOKEN'];ADMIN=int(os.environ['ADMIN_ID']);CARD=os.getenv('CARD','0000 0000 0000 0000')
TARIFF={'week':(7,int(os.getenv('WEEK_PRICE',29000))),'month':(30,int(os.getenv('MONTH_PRICE',89000)))}
dp=Dispatcher()
T={'uz':dict(hi='Salom! Maqsadingizni tanlang:',lose='Ozish',gain='Vazn olish',keep='Saqlash',kg='Vazningiz necha kg?',
 menu='📅 Haftalik menyu',budget='💰 Byudjet bo‘yicha',pantry='🥕 Uydagi mahsulotlar',excl='🚫 Yemaydiganlarim',sub='⭐ Obuna',prof='👤 Profil',
 askb='Bir haftalik byudjet (so‘m)?',askp='Uyda bor mahsulotlarni vergul bilan yozing:',aske='Allergiya yoki yoqtirmaydigan mahsulotlarni yozing (yo‘q bo‘lsa: -):',
 saved='Saqlandi',day='kun',total='Ishlatiladigan mahsulot narxi (taxminan)',shop='🛒 Xarid ro‘yxati',noprice='Narxlar hali to‘liq kiritilmagan, byudjet rejimi hozircha ishlamaydi.',
 over='⚠️ Bu byudjetga sig‘madi. Eng arzon variant:',none='Cheklovlar bilan yetarli retsept topilmadi.',unknown='Tanilmadi. Masalan: tuxum, guruch, tovuq',
 pay='{sum} so‘m ni kartaga o‘tkazing: <code>{card}</code>\nSo‘ng chek rasmini yuboring.',wait='Chek adminga yuborildi.',ok='✅ Obuna faollashdi',no='❌ To‘lov tasdiqlanmadi',need='Obuna kerak. Bepul sinov: 1 kun.',
 end='Obunangiz 1 kundan keyin tugaydi.',note='Bu shifokor maslahati emas. Kasallik, homiladorlik yoki allergiya bo‘lsa, mutaxassisga murojaat qiling. Tarkibni har doim tekshiring.',limit='Bugungi limit tugadi, ertaga davom eting.',active='Obuna faol, qoldi',inactive='Obuna faol emas'),
'ru':dict(hi='Здравствуйте! Выберите цель:',lose='Похудеть',gain='Набрать',keep='Поддерживать',kg='Ваш вес в кг?',
 menu='📅 Меню на неделю',budget='💰 По бюджету',pantry='🥕 Из моих продуктов',excl='🚫 Не ем',sub='⭐ Подписка',prof='👤 Профиль',
 askb='Бюджет на неделю (сум)?',askp='Напишите через запятую, что есть дома:',aske='Напишите аллергены и нелюбимые продукты (нет: -):',
 saved='Сохранено',day='день',total='Стоимость используемых продуктов (примерно)',shop='🛒 Список покупок',noprice='Цены ещё не заполнены, режим бюджета пока не работает.',
 over='⚠️ В бюджет не уложиться. Самый дешёвый вариант:',none='С такими ограничениями рецептов не хватает.',unknown='Не распознано. Например: яйца, рис, курица',
 pay='Переведите {sum} сум на карту: <code>{card}</code>\nЗатем пришлите фото чека.',wait='Чек отправлен администратору.',ok='✅ Подписка активна',no='❌ Оплата не подтверждена',need='Нужна подписка. Бесплатно: 1 день.',
 end='Подписка заканчивается через 1 день.',note='Это не медицинская консультация. При болезнях, беременности или аллергии обратитесь к врачу. Всегда проверяйте состав.',limit='Дневной лимит исчерпан, продолжите завтра.',active='Подписка активна, осталось',inactive='Подписка не активна')}
UZ={g[1].split()[0].split('/')[0]:g[1] for g in core.G}
def kb(rows): return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=a,callback_data=b) for a,b in r] for r in rows])
def main(t): return ReplyKeyboardMarkup(resize_keyboard=True,keyboard=[[KeyboardButton(text=t[a]),KeyboardButton(text=t[b])] for a,b in (('menu','budget'),('pantry','excl'),('sub','prof'))])
def parse_products(s):
    out=set()
    for w in s.lower().split(','):
        w=w.strip().replace("'",'‘')
        g=core.key(w)
        k=g[1] if g else next((v for p,v in UZ.items() if w.startswith(p)),None)
        if k: out.add(k)
    return list(out)
def active(u): return u.get('until',0)>time.time()

@dp.message(Command('start'))
async def start(m): await m.answer('Tilni tanlang / Выберите язык',reply_markup=kb([[('O‘zbek','l:uz'),('Русский','l:ru')]]))
@dp.callback_query(F.data.startswith(('l:','g:')))
async def pick(c):
    i=c.from_user.id;u=db.get(i);k,v=c.data.split(':')
    if k=='l':
        u['lang']=v;t=T[v];await c.message.answer(t['hi'],reply_markup=kb([[(t[g],'g:'+g) for g in ('lose','keep','gain')]]))
    else: u.update(goal=v,state='kg');await c.message.answer(T[u.get('lang','ru')]['kg'])
    db.put(i,u);await c.answer()

async def send_menu(m,i,budget=None,pantry=None):
    u=db.get(i);t=T[u.get('lang','ru')];prices=db.get(0)
    if not u.get('kg'): return await start(m)
    if not active(u) and u.get('trial'): return await subscribe(m,t)
    res=core.plan(core.target(u['goal'],u['kg']),prices,budget,pantry,u.get('excl',[]))
    if not res: return await m.answer(t['noprice'] if budget else t['none'])
    w,total=res
    if not active(u): w=w[:1];u['trial']=True
    u['week']=[([r['id'] for r in d],f) for d,f in w];u['have']=pantry or [];db.put(i,u)
    if budget and total>budget: await m.answer(t['over'])
    await show_day(m,u,0)
    if budget and active(u): await m.answer(f"{t['total']}: {total:,.0f}")
def title(r,l): return r.get('title_uz') if l=='uz' and r.get('title_uz') else r['title']
async def show_day(m,u,n):
    l=u.get('lang','ru');t=T[l];ids,f=u['week'][n];rs=[core.R[x-1] for x in ids]
    text=f"<b>{n+1}-{t['day']}</b> · ≈{sum(r['kcal'] for r in rs)*f:.0f} kcal · ×{f}\n"+''.join(f"\n• {html.escape(title(r,l))} ({r['kcal']*f:.0f})" for r in rs)
    rows=[[(title(r,l)[:40],f"r:{r['id']}:{n}")] for r in rs]+[[(str(d+1),f'd:{d}') for d in range(len(u['week']))],[(t['shop'],'shop')]]
    await m.answer(text,reply_markup=kb(rows),protect_content=True)
@dp.callback_query(F.data.startswith(('d:','r:','shop')))
async def view(c):
    u=db.get(c.from_user.id);l=u.get('lang','ru');m=c.message;p=c.data.split(':');await c.answer()
    if not u.get('week'): return
    if p[0]=='d': return await show_day(m,u,min(int(p[1]),len(u['week'])-1))
    if p[0]=='shop':
        w=[([core.R[x-1] for x in ids],f) for ids,f in u['week']]
        s=core.shopping(w,u.get('have',[]))
        return await m.answer('\n'.join(f"• {core.NAME[k][l]}: {g:.0f} g" for k,g in sorted(s.items(),key=lambda x:-x[1])) or '✓')
    if not active(u) and int(p[1]) not in u['week'][0][0]: return
    n=u.get('views',{});d=time.strftime('%Y%m%d')
    if n.get('d')!=d: n={'d':d,'n':0}
    if n['n']>=40: return await m.answer(T[l]['limit'])
    n['n']+=1;u['views']=n;db.put(c.from_user.id,u)
    r=core.R[int(p[1])-1];b=r['bju'] or ['?']*3;uz=l=='uz' and r.get('steps_uz')
    cap=f"<b>{html.escape(title(r,l))}</b>\n🔥 {r['kcal']} kcal · 🥩 {b[0]} g · 🧈 {b[1]} g · 🍚 {b[2]} g"
    await m.answer_photo(BufferedInputFile(core.watermark(f"food/{r['page']}.jpg",c.from_user.id),'meal.jpg'),caption=cap,protect_content=True)
    ing=r['ing_uz'] if uz else r['ing'];st=r['steps_uz'] if uz else r['steps']
    await m.answer(html.escape(('\n'.join('• '+x for x in ing)+'\n\n'+st)[:4000]),protect_content=True)

async def subscribe(m,t,u=None):
    u=u or db.get(m.chat.id);days=int((u.get('until',0)-time.time())/86400)+1
    st=f"{t['active']}: {days} {t['day']}" if active(u) else t['inactive']
    await m.answer(f"⭐ {st}\n\n{t['need']}",reply_markup=kb([[(f"{d} {t['day']} · {s:,} so'm",'buy:'+k)] for k,(d,s) in TARIFF.items()]))
@dp.callback_query(F.data.startswith('buy:'))
async def buy(c):
    u=db.get(c.from_user.id);u.update(plan=c.data[4:],state='pay');db.put(c.from_user.id,u)
    await c.message.answer(T[u.get('lang','ru')]['pay'].format(sum=f"{TARIFF[u['plan']][1]:,}",card=CARD));await c.answer()
@dp.message(F.photo)
async def receipt(m,bot:Bot):
    u=db.get(m.from_user.id)
    if u.get('state')!='pay': return
    u['state']='';db.put(m.from_user.id,u);x=f"{m.from_user.id}:{u['plan']}"
    await bot.send_photo(ADMIN,m.photo[-1].file_id,caption=f"{m.from_user.full_name} · {u['plan']} · {TARIFF[u['plan']][1]:,}",reply_markup=kb([[('✅','ok:'+x),('❌','no:'+x)]]))
    await m.answer(T[u.get('lang','ru')]['wait'])
@dp.callback_query(F.data.startswith(('ok:','no:')),F.from_user.id==ADMIN)
async def decide(c,bot:Bot):
    a,i,p=c.data.split(':');i=int(i);u=db.get(i);t=T[u.get('lang','ru')]
    await c.message.edit_reply_markup(reply_markup=None)   # one decision per receipt
    if a=='ok':
        u['until']=max(time.time(),u.get('until',0))+TARIFF[p][0]*86400;u['paid']=u.get('paid',0)+TARIFF[p][1];u['warned']=False;db.put(i,u)
    await bot.send_message(i,t[a]);await c.answer()

@dp.message(Command('grant'),F.from_user.id==ADMIN)
async def grant(m):
    try: i,d=map(int,m.text.split()[1:3])
    except ValueError: return await m.answer('/grant user_id days')
    u=db.get(i);u['until']=max(time.time(),u.get('until',0))+d*86400;db.put(i,u);await m.answer('OK')
@dp.message(Command('stats'),F.from_user.id==ADMIN)
async def stats(m):
    U=db.users();await m.answer(f"Users: {len(U)}\nActive: {sum(active(u) for _,u in U)}\nRevenue: {sum(u.get('paid',0) for _,u in U):,}")
@dp.message(Command('prices'),F.from_user.id==ADMIN)
async def prices(m): await m.answer_document(BufferedInputFile(core.price_csv(db.get(0)),'prices.csv'))
@dp.message(F.document,F.from_user.id==ADMIN)
async def upload(m,bot:Bot):
    try: p=core.read_csv((await bot.download(m.document)).read());db.put(0,p);await m.answer(f'OK: {len(p)}/{len(core.G)}')
    except Exception as e: await m.answer(f'CSV error: {e}')

@dp.message(F.text)
async def text(m):
    i=m.from_user.id;u=db.get(i);l=u.get('lang','ru');t=T[l];s=m.text;st=u.get('state','')
    act=next((k for x in T.values() for k in ('menu','budget','pantry','excl','sub','prof') if x[k]==s),None)
    if act:
        u['state']=act if act in ('budget','pantry','excl') else '';db.put(i,u)
        if act=='menu': return await send_menu(m,i)
        if act=='sub': return await subscribe(m,t)
        if act=='prof': return await start(m)
        return await m.answer(t[{'budget':'askb','pantry':'askp','excl':'aske'}[act]])
    if st=='kg':
        try: kg=float(s.replace(',','.'));assert 35<=kg<=250
        except (ValueError,AssertionError): return await m.answer(t['kg'])
        u.update(kg=kg,state='');db.put(i,u)
        return await m.answer(f"≈{core.target(u['goal'],kg)} kcal\n\n{t['note']}",reply_markup=main(t))
    if st=='budget':
        n=''.join(filter(str.isdigit,s))
        if n: return await send_menu(m,i,budget=int(n))
    if st=='pantry':
        have=parse_products(s)
        return await send_menu(m,i,pantry=have) if have else await m.answer(t['unknown'])
    if st=='excl':
        x=parse_products(s)
        if not x and s.strip()!='-': return await m.answer(t['unknown'])
        u.update(excl=x,state='');db.put(i,u)
        return await m.answer(t['saved']+': '+(', '.join(core.NAME[k][l] for k in x) or '-'))

async def remind(bot):
    while True:
        for i,u in db.users():
            if not u.get('warned') and 0<u.get('until',0)-time.time()<86400:
                try: await bot.send_message(i,T[u.get('lang','ru')]['end'])
                except Exception: pass
                u['warned']=True;db.put(i,u)
        await asyncio.sleep(3600)
async def run():
    bot=Bot(TOKEN,default=__import__('aiogram').client.default.DefaultBotProperties(parse_mode='HTML'))
    if os.getenv('PORT'):   # health port for Render
        async def h(r,w): w.write(b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok');await w.drain();w.close()
        await asyncio.start_server(h,'0.0.0.0',int(os.getenv('PORT')))
    job=asyncio.create_task(remind(bot));await dp.start_polling(bot)
if __name__=='__main__': asyncio.run(run())
