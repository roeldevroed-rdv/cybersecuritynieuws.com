# CyberSecurityNieuws.com – projectcontext voor Claude Code

Volledig geautomatiseerde Nederlandstalige cybersecuritynieuwssite (zoals thehackernews.com, maar beter).
Communiceer met de eigenaar in het **Nederlands**.

## Gekozen aanpak
- **Statische site** (Python + Jinja2) → map `dist/`, gehost op **GitHub Pages** (openbare repo, gratis), gekoppeld aan domein cybersecuritynieuws.com. Netlify is afgevallen: gratis plan ≈ 20 deploys/maand.
- **GitHub Actions** (`update.yml`): bij elke push bouwen + deployen naar Pages; elke 2 uur (met `ANTHROPIC_API_KEY`) eerst nieuws schrijven + `content/` committen.
- **Gratis alternatief voor de API**: de eigenaar laat Claude (Claude Code-sessie / geplande taak) zelf nieuws schrijven: `pipeline.fetch.gather` voor bronnen, `load_kev` voor KEV-check, artikel-JSON in `content/articles/` (type "nieuws", model "redactie (Claude)"), pushen naar main.
- **Content**: eigen Nederlandstalige artikelen *in eigen woorden* op basis van RSS-bronnen, altijd met bronvermelding. Nooit teksten of afbeeldingen van bronnen kopiëren.
- **Volledig automatisch publiceren** (geen goedkeuringsstap).
- **AI**: Anthropic API (`ANTHROPIC_API_KEY` als GitHub-secret), model instelbaar in `config.yaml` (standaard `claude-sonnet-5-5`).
  Let op: `claude-sonnet-5-5` accepteert geen geforceerde `tool_choice` (400) → writer gebruikt `auto` + `strict` schema + `fallbacks: "default"` (beta `server-side-fallback-2026-07-01`) en slaat `refusal` over.

## Onderscheidende features (t.o.v. The Hacker News)
- Elk artikel: **TL;DR** bovenaan + blok **"Wat moet je doen?"** met concrete stappen.
- Label **"Actief misbruikt"**: CVE's worden automatisch gecontroleerd tegen de CISA KEV-lijst.
- Dubbele berichten uit verschillende bronnen worden samengevoegd tot één artikel (clustering).
- **Twee-lagen indeling**: één hoofdthema per artikel + labels (regio, doelgroep, sector, technologie) — zie `config.yaml`.
- Ticker bovenaan = laatste 10 nieuwsberichten (met tijd + rood label bij actief misbruikt), Nederland/België-blok op de voorpagina, weekoverzicht, client-side zoeken, RSS, sitemap, dark mode.
- Geen afbeeldingen van bronnen; kaarten zijn typografisch met een kleuraccent per thema.

## Structuur
```
config.yaml              # site-instellingen, bronnen, thema's, labels
netlify.toml             # ongebruikt (Netlify-config, bewaard voor als)
pipeline/fetch.py        # RSS ophalen, clusteren, scoren, KEV-check
pipeline/writer.py       # Claude schrijft nieuws (write_article) en evergreen-gidsen (write_evergreen); GEO/SEO-regels, FAQ, image_query
pipeline/images.py       # gratis stockfoto via Pixabay (PIXABAY_API_KEY als GitHub-secret; Pexels gaf geen sleutels meer): origineel in content/fotos/<slug>.jpg, geen foto's met personen; build.py maakt /foto/<slug>.webp + /foto/og/<slug>.jpg met blauwe huisstijl-tint (covers.brand_photo). Pixabay is niet bereikbaar vanuit de Claude-omgeving: foto's worden in GitHub Actions opgehaald
pipeline/run.py          # orkestratie: `python -m pipeline.run` (of `--build` voor alleen bouwen)
pipeline/build.py        # statische sitegenerator → dist/; valideert links (intern bestaand, extern alleen bronnen/trusted_domains), /gidsen/, llms.txt, FAQPage/Breadcrumb JSON-LD
templates/               # base, _macros, home, list, article, week, search, about, 404
static/                  # style.css (standaard licht, donker alleen via toggle, kleur per thema), app.js (thema, ticker, zoeken, relatieve tijden), favicon.svg
.github/workflows/update.yml  # push → build+deploy GitHub Pages; cron 2 uur → schrijven (met API-sleutel) + commit + deploy
content/articles/*.json  # gegenereerde artikelen (1 JSON per artikel)
content/voorbeelden/     # fictieve voorbeeldartikelen (example: true, offset_hours)
content/seen.json        # al verwerkte bron-URL's
README.md                # installatie: GitHub, secret, GitHub Pages, domein (DNS), kosten
tools/nieuwsronde.py     # kandidaten zoeken + concepten valideren/opslaan voor de dagelijkse ronde
tools/instagram_post.py  # `klaarzetten <slug>` → content/instagram/<slug>/ (jpg-slides, reel, bijschrift; gepubliceerd op /ig/; niet in robots blokkeren, Meta haalt ze op), commit+push, dan `plaatsen <slug> [--reel]` via Graph API (token systeemgebruiker Publisher als netwerksecret graph.facebook.com; IG-user 17841457186203235; bedrijfsportfolio Cybersecuritynieuws.com, app CyberSecurityNieuws Publisher 1791706095464415). Log: content/instagram/gepost.json. Reels: bijschrift 'Ingesproken met een AI-stem.'
tools/nieuwsreel.py      # `python -m tools.nieuwsreel <video> <slug> <script.txt>`: HeyGen-presentatorvideo → reel met opener, jingle, ondertitels (wit op blauw, getimed op spraakpauzes, 1 regel per spraakblok), eigen nieuwstune bij opener+afsluiter (numpy-synthese, geen RTL-melodie kopiëren), geen AI-label in beeld (eigenaar: vermelding via bijschrift + Instagram-AI-label), afsluiter; HeyGen-watermerk (gratis account) nooit verwijderen/afdekken. HeyGen-connector beschikbaar; avatar: blonde nieuwslezeres in blauwe studio, naam **Sophie Carter** (fictief, gekozen door eigenaar 28 nov 2026): naambalk in beeld, bijschrift "Gepresenteerd door Sophie Carter, onze AI-presentator."; scripts openen met "Hoi, ik ben Sophie Carter, met het cybernieuws van vandaag." en sluiten met "Tot de volgende keer bij CyberSecurityNieuws."; HeyGen: avatar-look a007096748a94170bf9bb67d36a517e3 ("Merel"), stem 330290724a1b470fb63153f34d4c0183 ("Annie - Lifelike") met voice_settings {engine_settings: {engine_type: "mockingbird"}, locale: "nl-NL"} voor Nederlandse uitspraak (sinds 28 nov 2026, Creator-account: geen watermerk, 1080p) - NIET de standaardstem van de avatar; ondertitels altijd baseren op de exacte tekst uit get_video_scenes; files2.heygen.ai is geblokkeerd: eigenaar downloadt de video en stuurt hem in de chat
tools/nieuwsreel.py --social (30 nov 2026, eigenaar): twee versies per reel. LinkedIn = rustige versie (opener, begroeting, witte ondertitels, geen zoom). Instagram/TikTok = `--social --haak "…" --broll spec.json`: geen opener, begroeting eruit, grote haak-tekst eerste 2,8 s, GEEN zoom (eigenaar wil geen zoom), grotere ondertitels met *kernwoorden* in GEEL (alleen social), geluidseffecten, tussenbeelden (getal-teller, lijst, rood 'stempel' voor waarschuwingen zoals 'Claim niet bevestigd' – belangrijk bij onbevestigde claims), cover. Social-script bij voorkeur 20-35 s, zonder begroeting, eindigen met een vraag voor reacties. Instagram-handle is @cybersecuritynieuws (weergavenaam CyberSecurityNieuws.com).
tools/indexnow.py        # meldt recente pagina's aan bij IndexNow (workflow-job na deploy)
tools/instagram.py       # `python -m tools.instagram <slug>` → social/<slug>/: 5 carrousel-slides 1080x1350, reel.mp4 1080x1920 met Nederlandse vrouwenstem (Piper nl-nathalie, gratis; model wordt gedownload van GitHub-release naar ~/.cache; `--geen-stem` voor stil; reel in Instagram labelen als AI), voiceover.txt; cover in vaste opmaak (foto + kop onderin, ig_title/ig_highlight optioneel), bijschrift.txt (social/ staat in .gitignore)
```

## Status
- **LIVE** sinds 25 nov 2026 op https://cybersecuritynieuws.com (GitHub Pages, repo roeldevroed-rdv/cybersecuritynieuws.com, DNS bij TransIP: 4 A-records 185.199.108-111.153 + CNAME www → roeldevroed-rdv.github.io.).
- Google Search Console: domeinproperty geverifieerd via DNS-TXT bij TransIP (25 nov 2026). Sitemaps: sitemap.xml + news-sitemap.xml. Google Publisher Center: publicatie geverifieerd, logo's (vierkant + rechthoekig) ingesteld; Reader Revenue Manager niet gebruiken (27 nov 2026). Bing Webmaster Tools: geïmporteerd uit Search Console (27 nov 2026).
- E-mail (25 nov 2026): info@ (algemeen, privacy, JSON-LD, footer), redactie@ (tips/correcties), adverteren@. ImprovMX gratis (catch-all `*` → roeldevroed@gmail.com) voor ontvangen; versturen als redactie@ via Gmail 'Verzenden als' (smtp.gmail.com + app-wachtwoord). DNS bij TransIP: MX 10 mx1.improvmx.com. / 20 mx2.improvmx.com., SPF `v=spf1 include:spf.improvmx.com include:_spf.google.com ~all`, _dmarc p=none. Zoho bleek niet meer gratis.
- Mediakit (PDF): merk/mediakit/mediakit.html → Mediakit-CyberSecurityNieuws.pdf (playwright pdf). Tarieven zijn voorstel van Claude, eigenaar moet bevestigen.
- Google Analytics 4 (30 nov 2026): Metings-ID G-Q1FPCBT8W0 in config analytics.ga4 (eigen account "Cybersecuritynieuws", NIET het NextStep24-account van oud-werkgever); cookiebalk + Consent Mode v2 (standaard geweigerd), keuze in localStorage csn-cookies, link "Cookie-instellingen" in footer. Daarnaast Ahrefs Web Analytics (cookieloos, telt alle bezoekers, geen toestemming nodig): config analytics.ahrefs = data-key (1 dec 2026). Komen er ooit advertentienetwerken of andere tracking bij: cookiebalk uitbreiden met aparte keuze per categorie (ook dan weigeren even makkelijk als accepteren) en cookie-/privacytekst aanpassen.
- Weekbrief: `python -m tools.nieuwsbrief concept` zet concept-campagne in Brevo (nooit automatisch verzenden); `systeemmails` zet Brevo-sjablonen 1-4 in NL.
- Nieuwsbrief (25 nov 2026): **Brevo**, formulier "Website" gekoppeld via site.newsletter_action (templates/_nb_form.html: veld EMAIL, honeypot, locale nl; op home, /nieuwsbrief/ en onder elk artikel; bevestigingspagina's /nieuwsbrief/bijna-klaar/ en /nieuwsbrief/welkom/). gratis (300 mails/dag). API-sleutel als netwerksecret op omgeving `cybersecuritynieuws.com` voor api.brevo.com (header api-key, proxy injecteert; curl met `-H 'api-key: proxy-injected'`). Lijst id 2 "Nieuwsbrief CyberSecurityNieuws" (map 1), afzender info@ (id 1), domein geauthenticeerd (DKIM brevo1/brevo2 CNAME, brevo-code TXT, _dmarc met rua Brevo). Aanmeldformulier maakt eigenaar in Brevo-UI → action-URL in `site.newsletter_action`.
- 24 nov 2026: 8 nieuwsberichten + 6 startgidsen handmatig door Claude geschreven.
- Artikeltypes: "nieuws", "gids", "partner". run.py: `--build` (alleen bouwen), `--fotos` (foto's bij bestaande artikelen).

## Dagelijkse nieuwsronde (Claude-sessie, zonder API-kosten)
Geplande taak trig_01QzkdN6SJZcFzLiYDtdkmFa: elke 2 uur 07:23–23:23 (Europe/Amsterdam), 2–4 artikelen per ronde.
Nederlandse bronnen (NU.nl, NOS, Tweakers, NCSC, Computable; AG Connect en Data News gaven 404/405) staan in config met `snapshot: true` + `filter: security`; hun hosts zijn in de Claude-omgeving geblokkeerd (update_environment werd geweigerd), dus fetch.py valt terug op branch `bronnen` (elk uur gevuld door .github/workflows/bronnen.yml via tools/bronnen_ophalen.py). Workflow gepusht met akkoord eigenaar (25 nov 2026).
1. `python -m tools.nieuwsronde kandidaten` → top-verhalen (nog niet behandeld) + KEV-status; details in /tmp/nieuwsronde-kandidaten.json.
2. Alleen IT-/cybersecuritynieuws (geen algemeen nieuws, ook niet uit NU.nl/NOS; fetch.is_security filtert al, maar kies kritisch). Kies 2–4 verhalen: actief misbruikt / kritiek, Nederland & België, veel bronnen, relevant voor thuisgebruiker of mkb. Geen dubbelingen met recente artikelen.
3. Lees de bronnen (RSS-hosts zijn toegestaan in de omgeving; aanvullen met WebSearch). Gebruik alleen bevestigde feiten; benoem tegenstrijdigheden.
4. Schrijf concepten (JSON-lijst, velden: zie docstring van tools/nieuwsronde.py) in de stijl van bestaande artikelen: antwoord-eerst, 280–450 woorden, 2–3 vraaggerichte ##-kopjes, links naar bron(nen) + 1–3 interne links (/artikel/<slug>/ van gidsen of eerdere berichten), "Wat moet je doen?" 3–5 stappen, FAQ 2–3, meta 140–160 tekens. Geen AI-vermelding in de tekst.
5. `python -m tools.nieuwsronde opslaan /tmp/concepten.json` (controleert en voegt KEV toe), dan `python -m pipeline.run --build` en check "0 ongeldig verwijderd".
6. Commit (`content/`) en push naar main → GitHub bouwt, publiceert en meldt via IndexNow aan.
7. Instagram (sinds 30 nov 2026, besluit eigenaar na spamblokkade Meta (code 4 / 2207051): **minder automatisch, alleen grote namen**). Zet `instagram: true` alleen bij berichten over namen die het brede publiek kent (bijv. Microsoft, Apple, Google, WhatsApp/Meta, banken, Odido/KPN/VodafoneZiggo, PostNL, bol, grote overheidsdiensten, bekende NL/BE-bedrijven) of een echt groot datalek (veel getroffen mensen, bijv. tienduizenden+ of landelijk nieuws); verder niets (eigenaar 30 nov 2026); max. ~2 per dag. Na de push: wachten tot GitHub de foto's heeft gecommit (commit "Nieuwe artikelen/foto's …"), `git pull`, dan `python -m tools.instagram_post ronde` (plaatst max. 1 per ronde en max. 2 per dag, alleen `instagram: true`; gepauzeerd tot 3 dec 2026 18:00 UTC via PAUZE_TOT). Bij opnieuw een blokkade: niet herhaald proberen, eigenaar melden. Geen reels tenzij de eigenaar dat vraagt. Zet bij `instagram: true` ook `ig_title` (korte kop) en `ig_highlight` (max. 3 woorden).
8. LinkedIn (sinds 30 nov 2026): zet bij max. **2 topberichten per dag** (actief misbruikt, NL/BE, grote impact voor bedrijven) `linkedin: true` + `linkedin_tekst` (zakelijk, 2-4 zinnen, eindigt met bijv. 'Alle details:'; geen link, geen hashtags-spam, alleen feiten uit het artikel). Die komen in /linkedin.xml; Make.com (account eigenaar) plaatst nieuwe items automatisch op de LinkedIn-bedrijfspagina. Later eventueel eigen API-koppeling (Community Management API).

### Markt & bedrijven (sinds 25 nov 2026)
- Rubrieken (25 nov 2026 samengevoegd, 8 stuks): kwetsbaarheden, ransomware, datalekken, aanvallen (Aanvallen & malware), phishing, overheid (Overheid & wetgeving), ai, markt. Oude slugs → config `category_redirects` (redirectpagina's). Menu: 7 hoofdrubrieken (Kwetsbaarheden, Cyberaanvallen, Ransomware, Datalekken, Phishing, AI & security, Markt) + Gidsen + "Meer" (vanaf 1181px; 901-1180px: scrollbalk; t/m 900px: hamburgermenu #menuToggle, uitklaplijst).
- Rubriek `markt`. Vendorfeeds (Arctic Wolf, CrowdStrike, SentinelOne, Palo Alto, Check Point, ESET, Fortinet, Microsoft Security, Rapid7, HPE) + SecurityWeek M&A. Max. 1 marktbericht per ronde; alleen echt nieuws (overnames, investeringen, grote lanceringen, partnerships, ontslagen/leiderschap), geen reclame. Neutraal, ook als vendor adverteert.
- Bedrijfsprofielen "<Vendor>: wie zijn ze en wat doen ze?" (type gids, categorie markt, slug `<vendor>-wie-zijn-ze-en-wat-doen-ze`). Gedaan: Arctic Wolf (25 nov), CrowdStrike (26 nov), SentinelOne (27 nov), Palo Alto Networks (28 nov), Fortinet (29 nov), Check Point (30 nov), Sophos (1 dec), ESET (2 dec). Nog te doen (max. 1 per dag, in een ronde zonder marktnieuws): HPE (Aruba), Microsoft Security, Rapid7. Alleen gecontroleerde feiten (WebSearch), bronnen = persberichten/vakmedia. Later: vergelijkingen (bijv. MDR-aanbieders).
- Interviews met mensen bij vendoren: alleen echte interviews door de eigenaar; nooit verzinnen of citaten fabriceren.

## Pagina's & verdienmodel (24 nov 2026)
- Eigenaar/hoofdredacteur: Roel de Vroed (config `redactie`; foto nog toevoegen als static/img/… en `redactie.foto`).
- AI-vermelding (25 nov 2026, akkoord eigenaar): artikelen gaan zonder menselijke controle vooraf online, dus EU AI-verordening art. 50 vereist vermelding. Onder elk artikel (behalve type partner) staat `.ai-line` "Dit artikel is met behulp van AI geschreven op basis van de genoemde bronnen." /over/ en /redactie/ beschrijven dit eerlijk. Bronnen klein (één regel `.sources-line`). In de artikeltekst zelf geen AI-vermelding.
- Afbeeldingen: pipeline/covers.py maakt per artikel /og/<slug>.png (met titel, voor delen) en /beeld/<slug>.png (zonder titel, op de site). Pexels-foto heeft voorrang als `image` gezet is. Fonts in assets/fonts (OFL).
- Nieuwe pagina's: /redactie/ /contact/ (tipformulier via forms.tip_action) /adverteren/ (mediakit) /nieuwsbrief/ /privacy/ /cookies/ /colofon/ /producten/ + /product/<slug>/ (config `products`) /ransomware-tracker/ /patch-tuesday/ + news-sitemap.xml.
- Dreigingsniveau op voorpagina (build.threat_level). Advertenties via config `ads` (slots sidebar/artikel; met van/tot), anders huisadvertentie naar /adverteren/. Partnerartikel: type "partner" + `sponsor: {name,url}` → label Gesponsord, links rel=sponsored.
- Artikel-velden: `updated` (ISO) + `update_note` tonen "Bijgewerkt"/update-blok.
- Techniek (25 nov 2026): fonts zelf gehost in static/fonts (IBM Plex Sans/Mono, Newsreader; OFL), robots-meta via `{% block robots %}` (standaard max-image-preview:large), sitebeelden /beeld/*.webp, og-beelden PNG, alt = titel.
- SEO: WebSite+NewsMediaOrganization JSON-LD op home; verificatiecodes Google/Bing via config `zoekmachines`; IndexNow-sleutelbestand in dist/; standaard og-afbeelding static/og-default.png (block `ogimage`).
- Huisstijl (25 nov 2026): ORIGINEEL logo van eigenaar (assets/logo-origineel.png, transparant, witte tekst). Site-header: static/img/logo-licht.png (tekst donker, slot blauw; afgeleid van origineel) en logo-donker.png (dark mode). Favicon static/img/icon-32.png, apple-touch icon-180.png, static/logo-512.png (JSON-LD). covers.draw_logo gebruikt het origineel. static/logo.svg = oude natekening, niet meer in gebruik. Merkkleur blauw `--accent #0a8dff` (verloop #00a8ff→#005bff); rood `--danger` alleen voor badges actief misbruikt/kritiek en dreigingsniveau; alle rubrieken één kleur: merkblauw #0a7ee8 (geen kleur per rubriek, op verzoek eigenaar). og-default via covers.make_default_og. Redactiefoto (28 nov 2026): kantooromgeving, geen blauwe achtergrond meer.
- Sociale kanalen: config site.social (instagram, linkedin) → footer (icoon + naam) en sameAs in NewsMediaOrganization JSON-LD.
- Thema-attribuut heet `data-mode` (niet data-theme: botst met de Claude-artifactviewer).

- AI-redacteur **Milou Kristensen** (28 nov 2026, akkoord eigenaar): fictieve persona voor de AI-geschreven artikelen, als AI vermeld via de AI-regel onder elk artikel en /redactie/ (byline 'Door Milou Kristensen' zonder label: besluit eigenaar 28 nov 2026, na advies om het label te houden; /redactie/ met AI-badge en uitleg 'geen echt persoon', beeld = HeyGen-stockavatar "Maren" (vanaf 28 nov 2026): static/img/milou-kristensen.jpg). Config redactie.ai_redacteur. JSON-LD author = Organization (geen nep-Person). Nooit presenteren als menselijke redacteur of medeoprichter.
- Eigenaar wil een eigen AI-avatar (presenteert nieuws in studio), bijv. HeyGen/Synthesia (betaald); altijd AI-label, nooit andermans gezicht/stem.

## Eventueel later
- Patch Tuesday-overzicht, OG-afbeeldingen per artikel.
- RSS-URL's in `config.yaml` zijn op 24 nov 2026 getest en werken allemaal (net als de CISA KEV-feed).
- Optioneel: `output_config.effort` in writer.py verlagen (bijv. "medium") om API-kosten te drukken.
