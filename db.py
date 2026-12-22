import os,json,sqlite3
URL=os.getenv('DATABASE_URL')
def q(sql,a=()):
    if URL:
        import psycopg
        with psycopg.connect(URL) as c:
            cur=c.execute(sql.replace('?','%s'),a); return cur.fetchall() if cur.description else []
    with sqlite3.connect('bot.db') as c: return c.execute(sql,a).fetchall()
q('create table if not exists kv(id bigint primary key, d text)')
def get(i):
    r=q('select d from kv where id=?',(i,)); return json.loads(r[0][0]) if r else {}
def put(i,d): q('insert into kv(id,d) values(?,?) on conflict(id) do update set d=excluded.d',(i,json.dumps(d)))
def users(): return [(i,json.loads(d)) for i,d in q('select id,d from kv where id>0')]
