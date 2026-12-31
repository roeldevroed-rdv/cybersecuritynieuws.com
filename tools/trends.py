"""Waar zoeken Nederland en Belgie nu op? Leest de openbare RSS van Google Trends (alleen lezen).
Gebruik: python3 tools/trends.py"""
import re,html,urllib.request
for g in ('NL','BE'):
    try: t=urllib.request.urlopen(urllib.request.Request(f'https://trends.google.com/trending/rss?geo={g}',headers={'User-Agent':'Mozilla/5.0'}),timeout=25).read().decode()
    except Exception as e: print(g,e); continue
    its=re.findall(r'<item>(.*?)</item>',t,re.S); print('==',g,len(its))
    for i in its:
        f=lambda k:html.unescape((re.findall(rf'<{k}>(.*?)</{k}>',i,re.S) or [''])[0])
        print(f('title'),'|',f('ht:approx_traffic'),'|',f('pubDate')[5:22],'|',f('ht:news_item_title')[:110])
