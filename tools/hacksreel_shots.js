const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:900,height:1400},deviceScaleFactor:1.5});
const s=['bpost-gegevens-identiteitskaart-292000-belgen-gestolen-bij-hack','datalek-roompot-gegevens-gasten-2022-2025-gestolen-via-it-partner','hackers-stelen-creditcardgegevens-via-gehackte-scripts-op-webwinkels-digicert-en-barnes-noble'];
for(const [i,x] of s.entries()){await p.goto('http://localhost:8771/artikel/'+x+'/');await p.addStyleTag({content:'#cookiebar,.cookie,.ticker,[class*=cookie]{display:none!important}'});await p.waitForTimeout(400);
const el=await p.$('article')||await p.$('main');await el.screenshot({path:process.argv[2]+'/a'+i+'.png'});}
await b.close();})();
