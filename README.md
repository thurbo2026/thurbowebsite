# THURBO website

De website van THURBO, de ontwerpstudio van Thorben Contant en Beau Schellevis.

## Wat staat waar

- `index.html` is het ontwerp van de site: lettertypes, raster, menu en filters.
- `content/` bevat de inhoud, één bestand per onderdeel: `projecten.json`, `ander-werk.json`, `nieuws.json`, `studio.json`, `voorwaarden.json` en `instellingen.json`.
- `img/` bevat alle foto's en tekeningen.
- `.pages.yml` stelt het beheerscherm in.

## Inhoud aanpassen

Ga naar https://thurbo.nl/admin (dat stuurt door naar Pages CMS) en log in. De onderdelen staan daar in dezelfde volgorde als het menu op de site.
Daar voeg je projecten toe, zet je foto's erin of haal je ze weg. Na opslaan staat
de wijziging binnen een minuut op de site.

Tips:
- Link in een tekst: zet het woord tussen blokhaken en het adres erachter tussen haakjes, zoals [LA^ARC](https://www.la-rc.com/).
- Zet foto's op webformaat, rond 2000 pixels aan de lange kant.
- De eerste foto van een project is ook de miniatuur in het overzicht.
- De volgorde in het beheerscherm (slepen) is de volgorde op de site. De eerste 10 projecten met een foto staan ook in de slideshow op de homepage.
- Nieuws staat in drie lijsten, net als de drie rijen op de site: Eigen artikelen, Nieuws en Instagram.
- Projectadressen zijn /projecten/naam-van-het-project. Oude adressen met een nummer sturen vanzelf door.
- Nieuwe beelden krijgen na het opslaan vanzelf jullie naam en het auteursrecht in de bestandsgegevens.
- Bij "Ontworpen door" bepaal je de letter t, b of tb en het filter op naam.
- Het projectnummer gaat vanzelf op datum: het oudste project is 01. Vul dus bij elk project de datum in (jjjj-mm).

## Logo

Het logo is THURBO in Helvetica Neue Medium met een streep eronder. Maak de PNG's op een Mac of iPhone met de logopagina die Claude heeft gemaakt (https://claude.ai/artifact/Vkc5SEUbAHi1bGtQBc8931): die tekent het logo met de echte Helvetica van het apparaat.

## Vertalen

Laat je een veld met EN leeg, dan wordt het vertaald. Elke zondagavond controleert Claude de site (een geplande taak): lege Engelse velden en Engelse teksten waarvan het Nederlands is veranderd, krijgen een nieuwe vertaling. Een Engelse tekst die je zelf invult, blijft staan. Concepten worden pas vertaald als ze online gaan.

Hulpmiddel: `python3 .github/scripts/vertaal.py --lijst` toont wat vertaald moet worden; `--zet bestand.json` zet de vertalingen erin. Optioneel kan het ook direct na opslaan via DeepL (secret `DEEPL_KEY`).

## Portfolio (PDF)

Een vierkante PDF-portfolio (30 x 30 cm, als spreads) die uit de site-inhoud wordt gemaakt.

- **Wat erin komt:** vink in het beheerscherm bij een foto of tekening *In portfolio* aan (ook bij Ander Werk, voor de fotopagina). De volgorde in het beheerscherm is de volgorde in de PDF. Een project begint met de eerste aangevinkte foto; de rest wordt vanzelf over pagina's verdeeld (staande beelden naast elkaar, liggende groot op een rij).
- **Tekst:** per project kun je een korte *Portfoliotekst* (NL en EN) invullen; leeg = de gewone projecttekst.
- **Cv:** onderdeel *Portfolio-cv* in het beheerscherm (`portfolio/cv.json`), met een Engelse en een Nederlandse versie. Telefoonnummer en geboortedatum staan daar bewust niet in, want deze repository is openbaar: zet ze als secret op GitHub (Settings > Secrets and variables > Actions: `BEAU_TELEFOON`, `BEAU_GEBOORTEDATUM`).
- **Maken:** GitHub > Actions > *Portfolio maken* > *Run workflow*, kies wie en de taal (Engels of Nederlands), en klik op de groene knop. Na een paar minuten staat de PDF onderaan die run bij *Artifacts* (2 dagen bewaard). Dit werkt ook zonder Claude, ook op je telefoon in de browser.
- **Lokaal:** `python3 portfolio/maak_portfolio.py --wie Beau --taal nl --uit portfolio.pdf` (vraagt Python met Pillow en Google Chrome).
- Lettertype: Futura als die op de computer staat, anders Poppins (vrij lettertype, in `portfolio/fonts`).

## Online zetten

Cloudflare Pages, gekoppeld aan deze repository. Geen bouwcommando; de map is de root (`/`).
