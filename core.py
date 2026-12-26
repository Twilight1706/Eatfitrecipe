import json,re,random,csv,io
R=json.load(open('recipes.json',encoding='utf8'))
# regex ; uz ; ru ; grams per piece
G='''свинин|бекон|прошутто|ветчин(?![а-я]*\\s+из\\s+индейки);cho‘chqa go‘shti;свинина
курин\\w* печен|печен\\w* кур;tovuq jigari;куриная печень
курин|куриц;tovuq go‘shti;курица
индейк|индюш;kurka go‘shti;индейка
телят|говя|стейк|фарш;mol go‘shti;говядина/телятина
кролик;quyon go‘shti;кролик
лосос|сёмг|семг|форел;losos/forel;лосось/форель
тунец|тунц;tunes;тунец
кревет|морепрод;krevetka;креветки
хек|бел\\w+ рыб|треск|сибас|дорадо|тилапи;oq baliq;белая рыба
яйц|яиц;tuxum;яйца;55
греч\\w+ йогурт|йогурт;yogurt;йогурт
сметан;smetana;сметана
творог|творож;tvorog;творог
фет[аыу]|брынз;brinza (feta);фета
крем-сыр|рикотт;krem pishloq;крем-сыр
моцарел|чеддер|пармезан|халуми|твёрд\\w+ сыр|твердый сыр|буррат|сыр\\b|pishloq;qattiq pishloq;сыр
(?<!кокосовое )молок;sut;молоко
киноа;kinoa;киноа
булгур;bulg‘ur;булгур
греч(к|нев);grechka;гречка
рис\\b|риса;guruch;рис
овсян|хлопь;suli yormasi;овсянка
пшен|кускус;tariq/kuskus;пшено/кускус
макарон|паста\\b|орзо;makaron;макароны
нут\\b|нута;no‘xat;нут
фасол;loviya;фасоль
чечевиц;yasmiq;чечевица
тофу;tofu;тофу
хумус;xumus;хумус
авокадо;avokado;авокадо;150
огур|огурец;bodring;огурец;100
помидор|томат;pomidor;помидоры;100
брокколи;brokkoli;брокколи
цветн\\w+ капуст;gulkaram;цветная капуста
капуст;karam;капуста
шпинат;ismaloq;шпинат
руккол|салат|зелен|зелён|романо|айсберг|укроп|петрушк|базилик|мят\\w*|кинз;salat bargi/ko‘kat;салат/зелень
морков;sabzi;морковь;100
свекл|буряк;lavlagi;свёкла;150
картоф|картошк;kartoshka;картофель;100
баклажан;baqlajon;баклажан;200
цукини|кабач;qovoqcha;кабачок;200
тыкв;qovoq;тыква
перец болг|болгарск|сладк\\w+ перец;bulg‘or qalampiri;болгарский перец;150
гриб|шампин;qo‘ziqorin;грибы
лук;piyoz;лук;80
чеснок|чесноч;sarimsoq;чеснок;4
кукуруз;makkajo‘xori;кукуруза
горош|эдамаме;no‘xatcha;горошек
редис;rediska;редис;15
банан;banan;банан;120
лимон;limon;лимон;60
батат;batat;батат;200
яблок;olma;яблоко;150
груш;nok;груша;150
манго;mango;манго;250
киви;kivi;киви;75
клубник|малин|ягод|черник|вишн|шелковиц|черешн|голубик|ежевик|смородин|клюкв|брусник|облепих;rezavor mevalar;ягоды
орех|миндал|фундук|пекан|кешью|фисташ;yong‘oq;орехи
арахис;yeryong‘oq pastasi;арахис
кунжут;kunjut;кунжут
семен|семя|чиа;urug‘lar;семена
ананас;ananas;ананас
арбуз|дын\\w*;tarvuz/qovun;арбуз/дыня
апельсин|мандарин|грейпфрут;apelsin/greypfrut;апельсин/грейпфрут
нектарин|абрикос|персик;shaftoli/o‘rik;персик/абрикос
кокос;kokos;кокос
эритритол;eritritol;эритритол
какао|кероб|шоколад;kakao;какао
матча;matcha;матча
протеин;protein kukuni;протеин
имбир;zanjabil;имбирь
сливк;qaymoq;сливки
сливочн\\w+ масл;sariyog‘;сливочное масло
каперс;kapers;каперсы
гранат;anor;гранат
оливк\\w* масл|масл;yog‘;масло
мед\\b|мёд;asal;мёд
соев\\w+ соус;soya sousi;соевый соус
лаваш|пит[аы]|тортиль|хлеб;non/lavash;хлеб/лаваш;60'''
G=[(l.split(';')+['50'])[:4] for l in G.split('\n')]
NAME={g[1]:{'uz':g[1],'ru':g[2]} for g in G}
def key(s):
    s=s.lower()
    for g in G:
        if re.search(r'\b(?:'+g[0]+')',s): return g
def grams(line,piece):
    m=re.search(r'(\d+(?:[.,]\d+)?)\s*(?:[-–—]\s*\d+\s*)?(?:г|мл)\b',line)
    if m: return float(m[1].replace(',','.'))
    m=re.search(r'(\d+)\s*(?:шт|зубч)',line)
    return float(m[1])*piece if m else 0
def segs(line): return re.sub(r'((?:\d|\))\s*(?:г|мл|шт|л)\b\.?\)?)[,.]?\s+(?=[А-ЯЁ])',r'\1\n',line).split('\n')
def norm(line):
    s=re.sub(r'(яйц\w*\s+курин\w*|курин\w*\s+яйц\w*)','яйца',line.lower().replace('ё','е'))
    return re.split(r'\s+или\s+',re.sub(r'\([^)]*\)?','',s))[0]
def keys(line):
    s=norm(line)
    return [g[1] for g in G if re.search(r'\b(?:'+g[0]+')',s)]
for r in R:
    r['items']={};r['ik']=set();sc=r['serv_g']/r['yield_g'] if r.get('serv_g') and r.get('yield_g') and not r.get('per100') else 1
    for line in [s for l0 in r['ing'] for s in segs(l0)]:
        r['ik']|=set(keys(line));g=key(norm(line))
        if g: r['items'][g[1]]=r['items'].get(g[1],0)+(grams(line,float(g[3])) or (5 if 'л.' in line else 30))*sc
    txt=' '.join(r['ing']+[r['title']]).lower().replace('ё','е')
    r['all']={g[1] for g in G if re.search(r'\b(?:'+g[0]+')',txt)}
    t=r['title'].lower()
    if 'type' not in r: r['type']='b' if re.search('овсян|творож|йогурт|яичн|скрэмбл|скрембл|шакшук|фриттат',t) else 's' if 189<=r['page']<=208 or r['kcal']<250 else 'm'

def target(goal,kg):   # formulas from pages 1-2 of the book
    k={'lose':kg*28-500,'keep':kg*28,'gain':kg*32}[goal]
    return max(1300,round(k))
def cost(r,p): return sum(g*p.get(k,0)/1000 for k,g in r['items'].items())
def priced(r,p): return all(k in p for k in r['items'])

def plan(kcal,prices,budget=None,pantry=None,exclude=(),seed=None,prep=False):
    rnd=random.Random(seed)
    pool=[r for r in R if not r['check'] and not r['all']&set(exclude)]
    if budget: pool=[r for r in pool if priced(r,prices)]
    by={t:[r for r in pool if r['type']==t] for t in 'bms'}
    if len(by['b'])<3 or len(by['m'])<6: return None
    if prep: by={t:rnd.sample(v,min(len(v),{'b':1,'m':2,'s':1}[t])) for t,v in by.items()}
    slots='bmmsm' if kcal>2400 else 'bmms' if kcal>1700 else 'bmm'
    def score(r):
        s=rnd.random()
        if pantry: s+=4*len(set(r['items'])&set(pantry))/max(1,len(r['items']))
        return s
    def week(cheap):
        used={};days=[]
        for d in range(7):
            day=[]
            for t in slots:
                c=by[t] or by['m']
                day.append(max(c,key=lambda r:score(r)-2*used.get(r['id'],0)-cheap*cost(r,prices)/20000))
                used[day[-1]['id']]=used.get(day[-1]['id'],0)+1
            f=min(1.6,max(.7,kcal/sum(r['kcal'] for r in day)))
            days.append((day,round(f,2)))
        return days
    total=lambda w:sum(cost(r,prices)*f for d,f in w for r in d)
    for cheap in (0,.3,1,3,10):
        w=week(cheap)
        if not budget or total(w)<=budget: return w,total(w)
    return w,total(w)

def shopping(w,pantry=()):
    s={}
    for d,f in w:
        for r in d:
            for k,g in r['items'].items():
                if k not in pantry: s[k]=s.get(k,0)+g*f
    return s
def price_csv(p):
    p=p or {}
    o=io.StringIO();c=csv.writer(o);c.writerow(['key','russian','price_per_kg'])
    for g in G: c.writerow([g[1],g[2],p.get(g[1],'')])
    return o.getvalue().encode('utf-8-sig')
def swap(rid,day,exclude=()):
    r=R[rid-1];c=[x for x in R if not x['check'] and x['type']==r['type'] and x['id'] not in day and abs(x['kcal']-r['kcal'])<=120 and not x['all']&set(exclude)]
    return random.choice(c)['id'] if c else rid
SEC=[('🥩',{'cho‘chqa go‘shti','tovuq jigari','tovuq go‘shti','kurka go‘shti','mol go‘shti','quyon go‘shti','losos/forel','tunes','krevetka','oq baliq'}),
('🥛',{'smetana','tuxum','yogurt','tvorog','brinza (feta)','qattiq pishloq','krem pishloq','sut'}),
('🌾',{'kinoa','bulg‘ur','grechka','guruch','suli yormasi','tariq/kuskus','makaron','no‘xat','loviya','yasmiq','tofu','xumus','non/lavash'}),
('🧴',{'yog‘','asal','soya sousi','kunjut','urug‘lar','yong‘oq','yeryong‘oq pastasi'})]
def section(k): return next((e for e,s in SEC if k in s),'🥦')
def read_csv(b):
    t=b.decode('utf-8-sig');d=';' if ';' in t.split('\n')[0] else ','
    return {x['key']:float(x['price_per_kg'].replace(' ','')) for x in csv.DictReader(io.StringIO(t),delimiter=d) if x['key'] in NAME and (x['price_per_kg'] or '').strip()}

def _img(path):
    import os;from PIL import Image,ImageDraw
    if os.path.exists(path): return Image.open(path).convert('RGB')
    im=Image.new('RGB',(640,420),(228,241,232));d=ImageDraw.Draw(im);d.ellipse((230,110,410,310),fill=(196,224,206),outline=(160,200,175),width=4);return im   # placeholder when a photo file is missing
def missing_photos():
    import os;return sorted(r['page'] for r in R if not os.path.exists(f"food/{r['page']}.jpg"))
def watermark(path,uid):
    from PIL import ImageDraw;import io
    im=_img(path);d=ImageDraw.Draw(im,'RGBA')
    for y in range(40,im.height,120): d.text((20+(y//120%2)*60,y),f'ID {uid}',fill=(255,255,255,70))
    o=io.BytesIO();im.save(o,'JPEG',quality=85);return o.getvalue()
def clean(path,uid):
    import io
    im=_img(path);o=io.BytesIO()
    try: im.save(o,'JPEG',quality=88,comment=f'u{uid}'.encode())   # invisible mark, no text on the picture
    except TypeError: im.save(o,'JPEG',quality=88)
    return o.getvalue()

def apply_uz(d):
    for k,v in (d or {}).items():
        if k.isdigit() and int(k)<=len(R): R[int(k)-1].update(v)
def chart(wl,tg):
    from PIL import Image,ImageDraw;import io
    P=[w[1] for w in wl][-30:];W,H=640,320;im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
    lo=min(P+[tg])-1;hi=max(P+[tg])+1
    y=lambda v:H-30-(v-lo)/(hi-lo)*(H-60);x=lambda i:30+i*(W-60)/max(1,len(P)-1)
    d.line([(30,y(tg)),(W-30,y(tg))],fill=(210,120,120),width=1);d.text((32,y(tg)-12),f'{tg:g}',fill=(210,120,120))
    d.line([(x(i),y(v)) for i,v in enumerate(P)],fill=(40,150,80),width=3)
    for i,v in enumerate(P): d.ellipse((x(i)-4,y(v)-4,x(i)+4,y(v)+4),fill=(40,150,80));d.text((x(i)-10,y(v)-18),f'{v:g}',fill='black')
    o=io.BytesIO();im.save(o,'PNG');return o.getvalue()

_th={}
def thumb(rid):
    if rid not in _th:
        import io
        im=_img(f"food/{R[rid-1]['page']}.jpg");im.thumbnail((360,360))
        o=io.BytesIO();im.save(o,'JPEG',quality=75);_th[rid]=o.getvalue()
    return _th[rid]

UZMAP={g[1].split()[0].split('/')[0]:g for g in G}
def resolve(name):
    n=name.lower().replace('ё','е').replace("'",'‘').strip()
    return key(n) or next((g for p,g in UZMAP.items() if n.startswith(p)),None)
def parse_prices(text):
    """Lines like: 'курица 39990', 'яйца 18000 за 10 шт', 'рис 17000 за 0.9 кг'. First line may be 'магазин: korzinka'."""
    out={};bad=[];store='korzinka'
    for ln in text.splitlines():
        ln=ln.strip()
        m=re.match(r'(?i)^(?:магазин|store|do.?kon)\s*[:=]\s*(\S+)',ln)
        if m: store=m[1].lower();continue
        if not ln or not re.search(r'\d',ln): continue
        m=re.match(r'(?i)^(.+?)[\s:=—–-]+(\d[\d\s.]*)\s*(?:сум|сўм|so.?m)?(?:\s*(?:за|/|per|uchun)\s*(\d+(?:[.,]\d+)?)?\s*(кг|kg|гр|г|g|шт|dona|ta|литр|л|litr|мл|ml)\.?)?\s*$',ln)
        g=resolve(m[1]) if m else None
        if not m or not g: bad.append(ln);continue
        price=int(re.sub(r'[\s.]','',m[2]));n=float((m[3] or '1').replace(',','.'));u=(m[4] or 'кг').lower()
        kg=n*({'кг':1,'kg':1,'гр':.001,'г':.001,'g':.001,'литр':1,'л':1,'litr':1,'мл':.001,'ml':.001}.get(u) or float(g[3])/1000)
        if kg>0 and price>0: out[g[1]]=round(price/kg)
        else: bad.append(ln)
    return store,out,bad
def price_template():
    hint={'tuxum':' (за 10 шт)','sut':' (за 1 л)','yog‘':' (за 1 л)'}
    return 'магазин: korzinka\n# Впишите цену после названия. Без пояснений цена считается за 1 кг. Примеры: «яйца 18000 за 10 шт», «рис 17000 за 0.9 кг».\n'+'\n'.join(f"{g[2].split('/')[0]} {hint.get(g[1],'')}".rstrip()+' ' for g in G)
