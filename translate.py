# Run once: ANTHROPIC_API_KEY=... python translate.py   (paid API; safe to re-run)
import json,os,urllib.request
R=json.load(open('recipes.json',encoding='utf8'))
for r in R:
    if r.get('steps_uz'): continue
    ask='Translate this recipe into natural Uzbek (Latin). Fix obvious OCR typos, keep every number. Reply with JSON only: {"title_uz":"","ing_uz":[],"steps_uz":""}\n'+json.dumps({k:r[k] for k in ('title','ing','steps')},ensure_ascii=False)
    q=urllib.request.Request('https://api.anthropic.com/v1/messages',json.dumps({'model':'claude-haiku-5-5','max_tokens':3000,'messages':[{'role':'user','content':ask}]}).encode(),
      {'x-api-key':os.environ['ANTHROPIC_API_KEY'],'anthropic-version':'2023-06-01','content-type':'application/json'})
    try:
        a=''.join(b.get('text','') for b in json.load(urllib.request.urlopen(q))['content']);r.update(json.loads(a[a.find('{'):a.rfind('}')+1]))
        json.dump(R,open('recipes.json','w',encoding='utf8'),ensure_ascii=False,indent=1);print(r['id'],r['title_uz'])
    except Exception as e: print(r['id'],'failed',e)
