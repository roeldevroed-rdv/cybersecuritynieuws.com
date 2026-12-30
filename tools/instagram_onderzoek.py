"""Reels zoeken die ver boven de mediaan van hun eigen account scoren (1x per maand, skill ig-viral).
Leest openbare cijfers via de officiele Graph API (business_discovery), alleen zakelijke accounts; plaatst niets.
Gebruik: python3 tools/instagram_onderzoek.py [account ...]
"""
import sys,json,urllib.request,urllib.parse,urllib.error,statistics as st
from concurrent.futures import ThreadPoolExecutor
H=(sys.argv[1:] or 'fraudehelpdesk kassa bnnvarakassa consumentenbond safeonweb.be tweakersnet davemaasland wessel_het_ai_lokaal nos nosstories nu.nl rtlz iculture.nl cybersecuritygirl thehackernews testaankoop febelfin'.split())
F='username,name,followers_count,media_count,media.limit(30){caption,like_count,comments_count,view_count,media_product_type,timestamp,permalink}'
def get(h):
    u='https://graph.facebook.com/v21.0/17841457186203235?'+urllib.parse.urlencode({'fields':f'business_discovery.username({h}){{{F}}}'})
    try: return h,json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'Authorization':'Bearer proxy-injected'}),timeout=40))['business_discovery']
    except urllib.error.HTTPError as e:
        try: m=json.loads(e.read())['error'];return h,{'fout':(m.get('error_user_msg') or m.get('message'))[:70]}
        except Exception: return h,{'fout':e.code}
    except Exception as e: return h,{'fout':str(e)[:70]}
with ThreadPoolExecutor(4) as p: R=dict(p.map(get,H))
rows=[]
for h,d in R.items():
    if 'fout' in d: print('-',h,d['fout']);continue
    m=[x for x in d.get('media',{}).get('data',[]) if x.get('view_count')]
    med=st.median([x['view_count'] for x in m]) if m else 0
    print('+',h,'|',d.get('name'),'|',d['followers_count'],'volgers | reels',len(m),'| mediaan',med)
    if med and len(m)>=5: rows+=[(x['view_count']/med,h,x) for x in m]
print()
for r,h,x in sorted(rows,key=lambda t:-t[0])[:40]:
    if r>=2: print(f"{r:.1f}x {h} {x['view_count']} {x['timestamp'][:10]} {x['permalink']} | {(x.get('caption') or '')[:170]!r}")
