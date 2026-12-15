# Instrucțiuni pentru rutinele automate

Trei rutine scriu în acest depozit. Site-ul preia la 15 minute tot ce apare în `index.json`.

| Rutina | Când | Ce face |
|---|---|---|
| Știrile | la fiecare oră, pe Mac (`mac/verifica.py`) | cel mult 3 știri, numai dacă verificarea fără AI găsește ceva important |
| Cronicile | în fiecare noapte la 01:13 (ora României) | cronicile meciurilor alese din ziua precedentă + cronicile de etapă |
| Poveștile | luni, miercuri și vineri la 10:23 | o poveste lungă, legată de calendar |

Toate urmează `STIL.md` (vocea) și `ACOPERIRE.md` (ce intră și în ce ordine).

## Formatul articolului

`cronici/<id>.json`, cu `<id>` fără diacritice, cu cratime:

```json
{
  "id": "<id>",
  "titlu": "…",
  "rezumat": "1-2 fraze pentru lista de articole",
  "continut": "<p>…</p>",
  "categorie": "Știri | Povești | SuperLiga | Naționala | Champions League | Europa League | Conference League | Premier League | LaLiga | Serie A | Bundesliga | Ligue 1 | Copa Libertadores | Brasileirão | Liga Profesional",
  "etichete": ["<competiția>", "<echipele>", "<oamenii principali>", "<sezonul, ex. 2026/2027>"],
  "imagine": "<id>.jpg",
  "data_publicare": "AAAA-LL-ZZ hh:mm",
  "anunt": false
}
```

- **Știri:** `<AAAA-LL-ZZ>-stire-<subiect>`. `categorie` = competiția despre care e știrea („SuperLiga”, „Serie A”, „Champions League”…), ca să apară în secțiunea ei; „Știri” doar când nu ține de nicio competiție (ex. un român în Qatar). Site-ul adaugă oricum și categoria competiției, după echipele din text. `data_publicare` e ora evenimentului sau a primei surse, niciodată în viitor.
- **Cronici:** `<AAAA-LL-ZZ>-<gazde>-<oaspeti>`, plus câmpul `meci`: `{ "data", "scor": [gazde, oaspeti], "marcatori": { "gazde": [{"nume","minut"}], "oaspeti": [...] } }`. Numărul de goluri trebuie să dea exact scorul.
- **Cronici de etapă:** `<AAAA-LL-ZZ>-etapa-<nr>-<competitie>` (ex. `2026-11-03-etapa-11-serie-a`), fără câmpul `meci`.
- **Povești:** `<AAAA-LL-ZZ>-poveste-<subiect>`, `"categorie": "Povești"`, plus `"serie": "Legende | Meciuri care n-au murit niciodată | Stadioane | Ce s-a întâmplat cu… | Generația de Aur | Derby-uri"`.

**Coperta** e un afiș fără titlu (site-ul scrie titlul peste partea de jos a imaginii). `cronici/<id>.coperta.json`:

```json
{ "titlu": "…", "data": "AAAA-LL-ZZ hh:mm",
  "rubrica": "Champions League", "subtitlu": "Feyenoord – Inter",
  "competitie": "champions-league", "cluburi": [2959, 2697], "scor": [0, 2], "fata": "cristi-chivu", "fundal": "stadion-noaptea" }
```
- `rubrica` – textul de pe bandă și culoarea copertei: competiția („SuperLiga”, „Champions League”) sau departamentul („Transferuri”, „Declarații”, „Povești”).
- `subtitlu` – un rând scurt, cel mult 25 de caractere: etapa, omul, locul și anul. Nu apare când e scor.
- `competitie` – slug din `unelte/competitii.json` (emblema competiției). Pune-l mereu când știrea ține de o competiție.
- `cluburi` – ID-urile Sofascore ale cluburilor (1 sau 2), din `unelte/cluburi.tsv` (`python3 unelte/sigla.py id "FCSB"`). Club nou: `python3 unelte/sigla.py cauta "Nume"`, apoi `python3 unelte/sigla.py adauga <id> "Nume" "alias1,alias2"` și verifică sigla. La cronici: gazdele primele.
- `scor` – doar la cronici și la știrile despre un rezultat.
- `fata` – portretul omului din centrul știrii (vezi mai jos). Când e portret, pune cel mult un club.
- `fundal` – o fotografie de atmosferă (stadion, tribună, gazon, minge) din `unelte/fotografii/fotografii.json`. Refolosește fundalurile existente; adaugă unul nou doar când e potrivit subiectului (stadionul meciului, de exemplu).
- Apoi `node unelte/coperta-stire.js cronici/<id>.coperta.json cronici/<id>.jpg`. **Uită-te la imagine** înainte de commit.

**Portretele și fotografiile.** Doar fotografii cu licență liberă sau primite cu acord. Nu folosi niciodată fotografii de agenție sau de pe site-urile de știri.
- Căutare în toate sursele (Openverse = Flickr Creative Commons + Wikimedia Commons; Unsplash, Pexels, Pixabay dacă există chei): `python3 unelte/fotografii.py cauta "Cristian Chivu"`. Rezultatele sunt numerotate, cu licența, autorul și adresa.
- Portret dintr-un rezultat: `python3 unelte/fotografii.py portret <nr> "Nume Prenume" ["alias"]`. Sau direct din Wikipedia: `python3 unelte/fete.py wiki "Nume Prenume" "Titlul paginii" [ro|en] ["alias"]`. Rezultatul: `unelte/fete/<slug>.png` plus intrarea din `unelte/fete/fete.json` (credit, sursă, fotografia originală).
- Fundal de copertă: `python3 unelte/fotografii.py cauta "football stadium night" --surse unsplash,pexels,pixabay,openverse`, apoi `python3 unelte/fotografii.py fundal <nr> "nume-scurt"` → `unelte/fotografii/`.
- Verifică fotografia: omul trebuie să fie chiar cel căutat (pe Unsplash, Pexels și Pixabay aproape niciodată nu e), iar fundalul să nu arate sigle de sponsori sau oameni prezentați drept altcineva.
- Verifică `unelte/fete/fete.json` înainte: dacă omul are deja portret, folosește-l.
- În articol: `"fata": "<slug>"` (portretul de pe copertă), opțional `"persoane": ["<slug>", …]` (cel mult 2) și `"fundal": "<slug>"` (aceleași valori ca în coperta.json). Site-ul pune singur fotografia în articol, după al doilea paragraf, cu autorul și licența, plus creditele copertei la final. Nu scrie tu creditele.
- Dacă pagina Wikipedia nu are o fotografie liberă, coperta rămâne fără portret: sigle și emblemă.

**Clasamentul** apare singur la finalul articolului (date LiveScore): site-ul găsește competiția după categorie, etichete sau echipele din titlu și evidențiază echipele pomenite. Când competiția nu reiese clar (ex. o știre despre un jucător, cu categoria „Știri”), pune `"clasament": "<slug>"` – unul dintre `superliga`, `premier-league`, `laliga`, `serie-a`, `bundesliga`, `ligue-1`, `champions-league`, `europa-league`, `conference-league`, `brasileirao`, `liga-profesional`. `"clasament": false` = fără clasament (ex. o știre despre echipa națională). Poveștile nu au clasament.

**Rezumatul video** (la cronici și la știrile despre un meci): `"video": "https://www.youtube.com/watch?v=<ID>"` și `"video_sursa": "<canalul>"`. Doar rezumatul oficial: Orange Sport, Prima Sport, Digi Sport, Superliga România (canalul oficial al ligii, youtube.com/@SuperligaRomaniei); canalele oficiale ale competițiilor și cluburilor (Serie A, LaLiga, Bundesliga, UEFA etc.). Caută-l cu `python3 unelte/video.py "Echipa A" "Echipa B" "2-1" --data AAAA-LL-ZZ` (data meciului): unealta caută pe YouTube și verifică prin oEmbed că el vine de pe un canal oficial (lista din `unelte/video.py`) și că titlul are ambele echipe și scorul; întoarce direct câmpurile `video` și `video_sursa`. Dacă întoarce `{}`, nu există încă un clip oficial: nu pune altul. Unealta respinge clipurile publicate înainte de meci sau la mult timp după (meciuri vechi cu același scor). Fără clipuri de la fani sau Shorts. Dacă nu există încă, rutina de noapte îl adaugă mai târziu, cu `"actualizat"` și lista `"actualizate"` din `index.json`. **Rutina de noapte trece în fiecare noapte prin cronicile și știrile de meci din ultimele 7 zile care nu au încă `"video"` și îl adaugă unde unealta găsește unul oficial.**

**Articolele video („Video: golurile din X – Y”)** – le scrie rutina video (de 3 ori pe zi, în cloud); rutina de știri doar pune `"video"` în știrile ei. Pentru meciurile importante ale zilei (echipe românești, naționala, românii din străinătate, derby-urile și meciurile mari din cupele europene și marile campionate), când `unelte/video.py` găsește un rezumat oficial, scrie și un articol video separat: `"tip": "video"`, `"video_url": "<linkul>"`, `"video_sursa": "<canalul>"`, titlu de forma „Video: golurile din Echipa A – Echipa B 2-1” (sau „Rezumat video: …”), 120–250 de cuvinte cu golurile (marcator, minut) și momentele-cheie, plus link spre cronica sau știrea meciului. Fișierul: `cronici/<AAAA-LL-ZZ>-video-<echipa-a>-<echipa-b>.json`, cu coperta obișnuită (`node unelte/coperta-stire.js`, cu `competitie` și `cluburi`), cu rubrica „Video”. **Coperta articolului video e imaginea clipului** (decizia redacției din 14.11.2026): `python3 unelte/coperta-video.py <link> cronici/<id>.jpg "Video"` (pune peste ea butonul ▶, banda „Video” și sigla EuroGol). În articol scrie mereu sursa clipului („Video: Superliga România / YouTube”, câmpul `video_sursa`). Doar clipuri de pe canale oficiale. Cel mult 6–8 articole video pe zi, fără clipuri de la fani, reîncărcări sau Shorts.

**Golurile din campionatele externe.** Și pentru meciurile mari din Premier League, LaLiga, Serie A, Bundesliga, Ligue 1, cupele europene și America de Sud (derby-uri, primele echipe, meciuri cu români), când există rezumatul oficial (canalul ligii, al competiției sau al televiziunii cu drepturi): articol video cu cronica meciului în română, 250–450 de cuvinte, scrisă de la zero după relatările oficiale (site-ul ligii, al cluburilor, UEFA) și după alte surse de presă, nu traducere cuvânt cu cuvânt a unui singur articol. Marcatorii, minutele și scorul confirmate în două surse. Declarațiile din presa străină se traduc fidel, scurt, cu sursa („a declarat pentru Sky Sport Italia”). Semnează redactorul departamentului (Vlad Ene pentru marile campionate, Mihai Georgescu pentru cupele europene, Raul Neagu pentru America de Sud), în vocea lui din STIL-REDACTORI.md.

**Naționalele Europei** (categoria „Naționalele Europei”, secțiune separată pe prima pagină și în meniu, din 14.11.2026): meciurile echipelor naționale europene fără România – Liga Națiunilor, preliminariile CM/CE, turneele finale, amicalele importante (Franța, Spania, Anglia, Italia, Germania, Portugalia, Olanda, Belgia, Croația etc., plus adversarii României din grupă). Pune `"categorie": "Naționalele Europei"` și `"clasament": false`. Le semnează Vlad Ene (marile campionate). Meciurile României rămân la „Naționala” (Răzvan Petrescu). În pauzele pentru meciurile echipelor naționale, rutina de știri și rutina video acoperă și aceste meciuri: cronici scurte, reacții, articole video cu golurile.

**Jucătorii și antrenorii („În acest articol”).** Site-ul găsește singur, în text, oamenii din `unelte/persoane/persoane.json`, le pune bulinele după primul paragraf și pe imaginea de sus și îi adaugă ca etichete. Pentru un om important din știre care nu e în registru: `python3 unelte/persoane.py cauta "Nume Prenume"`, apoi `python3 unelte/persoane.py adauga <nr> "Nume Prenume" jucator|antrenor "Club" ["alias"]` (doar fotografii cu licență liberă; uită-te la fotografie: trebuie să fie chiar omul căutat). La prima pomenire scrie numele complet.

**Semnătura:** nu pune câmpul `autor`. Site-ul alege singur redactorul după subiect (`tema/eurogol/inc/redactori.php`): SuperLiga – Andrei Toma, Naționala și stranierii – Răzvan Petrescu, Cupele europene – Mihai Georgescu, Marile campionate – Vlad Ene, Transferuri – Cătălin Dumitru, America de Sud – Raul Neagu, Povești – Sorin Avram, Declarații și opinii – Cristian Manolache. Câmpul `autor: { login, nume }` se folosește doar pentru texte trimise de oameni reali, care semnează cu numele lor. **Înainte să scrii**, află semnătura cu `python3 unelte/redactor.py <id> "<titlu>" "<categorie>" [etichete] [--cronica]` și scrie în vocea acelui redactor, după STIL-REDACTORI.md (ton, structură, lungime, titlu).

**`index.json`:** fiecare articol nou se adaugă la începutul listei `cronici` (cel mult 200). Articolele completate intră în lista `actualizate`.

## Rutina orară de știri

Promptul complet e în `mac/prompt.md`. Pe scurt:
1. `mac/verifica.py` citește, fără AI, Google News (16 căutări în română) și fluxurile RSS românești și străine din `mac/config.json`. Dă fiecărui titlu un scor (nivelul din ACOPERIRE.md + câte publicații scriu despre același subiect) și pornește Claude numai dacă cel mai bun scor trece de prag.
2. Claude grupează pe subiecte, alege cel mult 3 și scrie știrile.
3. Sursele folosite sau respinse se trec în `presa/vazute.json` (`{ "<url>": "<id> | ignorat" }`).

**Surse:** presa română (GSP, ProSport, Sport.ro, Digi Sport, Fanatik, Golazo, Antena Sport) și, pentru confirmare, presa din țara subiectului: BBC Sport, The Athletic (Anglia), Marca, AS, Mundo Deportivo (Spania), Gazzetta dello Sport, Corriere dello Sport (Italia), Kicker (Germania), L'Équipe (Franța), ge.globo (Brazilia), Olé, TyC Sports (Argentina). Plus site-urile oficiale: UEFA, CONMEBOL, FRF, LPF, cluburile. Linkurile Google News se decodează cu `python3 -I unelte/gndecode.py <link>`.

## Rutina de noapte: cronicile

1. **Ce meciuri s-au jucat ieri?** Caută pe web (Flashscore, Sofascore, site-urile competițiilor) rezultatele din competițiile din ACOPERIRE.md.
2. **Alege** după ACOPERIRE.md: meciurile cu cronică separată (derby-uri, naționala, echipele românești în Europa, Champions League în eliminatorii, Libertadores din optimi), apoi campionatele care au terminat etapa și primesc cronica etapei (top 5 luni dimineața, SuperLiga după ultimul meci al etapei, Brazilia și Argentina o dată la două săptămâni).
3. **Există deja?** Dacă `cronici/<data>-<gazde>-<oaspeti>.json` sau cronica etapei există, sari peste.
4. **Faptele** din cel puțin două surse: scorul final și la pauză, marcatorii cu minute, eliminările, momentele-cheie (VAR, penalty-uri), clasamentul, următorul meci.
5. **Scrie** după STIL.md, apoi coperta, `index.json`, commit și push: `Cronici: <lista scurtă>`.
6. **Maximum 10 articole** pe noapte. Dacă sunt mai multe, păstrează ordinea priorităților și lasă restul.

## Rutina de povești

1. Uită-te în `calendar-povesti.json` și în programul săptămânii: o aniversare rotundă (10, 20, 25, 30… ani), un derby important în weekend sau adversarul european al unei echipe românești.
2. Alege **un subiect** care nu a mai fost scris (caută în `cronici/*-poveste-*.json`).
3. Strânge faptele din surse serioase: arhive de presă, RSSSF, site-urile oficiale, Wikipedia doar ca punct de plecare, niciodată ca singură sursă. Fiecare scor, dată și citat se confirmă în două surse.
4. Scrie 1.200–2.500 de cuvinte după STIL.md, cu o scenă la început și cu legătura spre prezent la final.
5. Commit: `Poveste: <titlu>`.

## Reguli comune
- Nimic inventat. Ce nu se poate confirma nu se scrie.
- Textul e scris de la zero. Nu copiem fraze din surse și nu urmăm structura unui articol-sursă.
- Înainte de commit verifică încă o dată numele, cifrele, datele și zilele săptămânii.
- Dacă faptele nu pot fi confirmate, nu face commit și spune asta în raport.

## Aplicația (PWA) și notificările

Din tema 2.8.0, eurogol.ro se instalează ca aplicație (Android: butonul „Instalează aplicația”; iPhone: Partajează → „Adaugă pe ecranul principal”) și merge și fără internet (paginile citite recent). Codul e în `tema/eurogol/inc/pwa.php`, după modelul de la Poveștile Științei; iconițele în `tema/eurogol/assets/pwa/`.
Notificări automate, la publicare (doar articole din ultimele 24 de ore): cronicile meciurilor (articolele cu câmpul „meci”) și transmisiile live (eticheta „Live”). Știrile obișnuite și poveștile NU trimit notificări.
Admin: GET /wp-json/eg/v1/push-stare (abonați, ultima notificare), POST /wp-json/eg/v1/push-trimite {post: id} sau {titlu, text, url}. Cheile VAPID sunt generate pe server, în opțiunile WordPress, nu în depozit.

## Citarea surselor (regulă editorială, 15.12.2026)

Regula citării surselor (George, 15.12.2026, ca la Poveștile Științei): faptele de interes public, ușor de găsit și verificabile din mai multe surse (scor, marcatori, clasament, program, rezultate, subiecte acoperite la fel de mai multe publicații) se scriu FĂRĂ sursă în text, cu structura și stilul nostru; rămân totuși confirmate din cel puțin două surse. Sursa se numește în text („potrivit …”, „a declarat pentru …”, opțional cu link pe numele publicației) DOAR pentru declarații și citate, interviuri, exclusivități și informații găsite la un singur site, evenimente negăsite în altă parte și analize sau calcule proprii ale unei publicații. Fără listă „Surse:” la final. Nu se aplică retroactiv articolelor deja publicate.
