# Jurnal

## 2026-12-25 - Etapa 0
- Sistem: Linux, 4 procesoare, 15 GB RAM, 61 GB liberi, Python 3.13, Git 2.43. Peste minimul Freqtrade (2 GB RAM, 2 vCPU).
- Docker 29.10 și Compose sunt instalate, dar serviciul Docker nu este pornit.
- Freqtrade curent pe PyPI: 2026.11.
- Rețeaua bloca OKX, Kraken și Telegram; utilizatorul a permis accesul.
- API OKX EU funcționează: BTC/EUR și ETH/EUR active, date bune din august 2024.
- Propus: OKX EU, în principal pentru comisioane. Detalii în PLAN.md.
- Raport rapoarte/scenarii.html: scenarii ipotetice (nu rezultate) și repere reale. Din august 2024, 1.000 € au devenit 623 € (buy-and-hold) sau 655 € (DCA).

## 2026-12-26 - Etapa 1
- Utilizatorul a acceptat OKX EU, limitele de risc și instalarea.
- Freqtrade 2026.11 rulează în Docker: dry-run, spot, 1.000 EUR virtuali, lumânări live BTC/EUR și ETH/EUR, fără erori în log.
- Panoul cere parolă și ascultă doar local. Captură: rapoarte/panou-etapa1.png.
- StaiStrategy nu cumpără niciodată; este doar pentru verificare.
- Încă neprogramate: pierderea maximă zilnică și opririle la 10% și 15% (etapa 3).

## 2026-12-26 - Etapa 2
- Descărcat de la OKX EU, 15m și 1h: BTC/EUR și ETH/EUR din august 2024, BTC/USDT și ETH/USDT din ianuarie 2021.
- Verificare: 0 lumânări lipsă, duplicate sau invalide; 1h coincide cu 15m în toate orele.
- Slăbiciune: 2,8% (BTC) și 3,5% (ETH) din lumânările EUR de 15m au volum zero, mai ales septembrie 2025 - aprilie 2026.
- Scăderi acoperite: 2022 (BTC -65%, ETH -68%), 2025 și 2026.
- Perioada de la 1 iulie 2026 este pusă deoparte pentru testul final.
- Datele nu intră în git; se refac cu lab/descarca.sh și lab/verifica.sh.

## 2026-12-26 - Unelte externe
- Adăugat: 4 skill-uri text din emrebekar/freqtrade-skills (fd06fa3).
- Respins: serverele MCP pentru Freqtrade (pot porni, opri și forța tranzacții), plugin-urile din catalog (conturi externe sau altă piață), hook-ul pachetului (ar bloca pornirea dry-run-ului nostru), căutarea automată de strategii "după țintă" (risc de supra-potrivire).

## 2026-12-26 - Etapa 3: nicio strategie nu trece
- Testate: TrendEMA, RevenireRSI, BreakoutDonchian; 15m și 1h; parametri clasici, neoptimizați. Numai perioada de construire (EUR aug 2024 - dec 2025; USDT 2021 - iul 2024).
- Cu cost de 0,25% pe parte: toate cele 12 combinații pierd (EUR -17% până la -70%; USDT -6% până la -83%).
- Fără costuri, pe EUR: între -0,7% și +15%. Avantajul brut este prea mic ca să acopere costurile.
- Repere EUR: cumpără și ține +34% (scădere 49%), 50% investit +17% (32%), DCA -2% (37%).
- Limite verificate din tranzacții: max 2 poziții, sub 25% pe poziție, cea mai rea pierdere -3,5%; pauza la 10% oprește intrările (testată). Limita zilnică folosește doar pierderile închise.
- 39-67% din ieșiri sunt prin stop-loss: stop-ul de minimum 1% poate fi prea strâns (ipoteză, netestată).
- Greșeli găsite și corectate: exact 10% nu declanșa pauza (rotunjire); scriptul de rulare ascundea erori; verificarea limitei zilnice număra greșit.
- Perioada de validare (2026 H1) și testul final au rămas neatinse.
- Rezultate: rapoarte/etapa3.txt. Se refac cu lab/backtest.sh și lab/raport.sh.

## 2026-12-26 - Etapa 3b: filtru "stai" după trendul mare
Stabilit ÎNAINTE de rulare:
- Singura schimbare: intrare numai dacă ultima închidere zilnică e peste media de 200 de zile a perechii.
- Aceleași strategii, parametri, perioadă de construire, costuri. O singură încercare.
- O combinație trece dacă, la cost de bază: profit peste 0 pe EUR și pe USDT, scădere maximă sub 15%, cel puțin 100 de tranzacții pe EUR+USDT.

Rezultat: filtrul NU trece. 0 din 12 combinații îndeplinesc criteriile.
- EUR cu costuri: pierderile scad (de la -17..-70% la -8..-45%), dar toate rămân negative; tranzacțiile se înjumătățesc aproximativ.
- EUR fără costuri: -3% până la +6% (înainte -0,7% până la +15%). Filtrul nu adaugă avantaj, doar tranzacționează mai rar.
- Cea mai bună: Breakout 1h (EUR -7,7%, USDT +0,9%, scădere 14-18%).
- Verificat: 0 intrări contra trendului, limite respectate; controlul fără filtru dă aceleași cifre (172 tranzacții, -19%).
- Greșeală corectată: verificarea mea lua ziua greșită la intrările de la 00:00.
- Detalii: rapoarte/etapa3b-filtru.txt. Se reface cu TREND=1 lab/backtest.sh și lab/raport.sh backtest_results_trend.

## 2026-12-27 - GitHub
- Proiectul este în repository-ul privat Eusebiu12355/trading-lab. Utilizatorul vrea puține conversații (una pe etapă mare) și consum mic.
- Testul pe 4h este propus, încă neaprobat.

## 2026-12-27 - Etapa 3c: aceleași strategii pe 4h
Aprobat de utilizator. Stabilit ÎNAINTE de descărcarea datelor de 4h și de rulare:
- Singura schimbare față de etapa 3: lumânări de 4h (execuție verificată pe 15m). Fără filtrul de trend.
- Aceleași strategii, parametri (în număr de lumânări), limite de risc, perioadă de construire și costuri. O singură încercare: fără ajustări după rezultat.
- O combinație trece dacă, la cost de bază (0,25% pe parte): profit peste 0 pe EUR și pe USDT, scădere maximă sub 15% pe fiecare, cel puțin 100 de tranzacții pe EUR+USDT.
- Cost dublu, fără cost și reperele: doar informativ.
- Dacă nu trece niciuna: 4h se respinge. Dacă trece vreuna: e doar candidată; validarea 2026 H1 se face separat, cu acordul utilizatorului.
- Limite știute dinainte: a treia rundă pe aceeași perioadă (risc de noroc); stop-ul rămâne 1-3%, probabil strâns pentru 4h; încălzirea de 400 de lumânări scurtează perioada cu circa 2 luni.

Rezultat: 2 din 3 trec criteriile. Sunt doar candidate, nu strategii dovedite.
| 4h, cost de bază | EUR profit / scădere | USDT profit / scădere | tranzacții | verdict |
|---|---|---|---|---|
| TrendEMA | +15,6% / 4,4% | +76,3% / 10,5% | 113 | trece |
| BreakoutDonchian | +14,1% / 5,7% | +40,7% / 11,0% | 164 | trece |
| RevenireRSI | -6,0% / 10,7% | -28,5% / 31,0% | 327 | respinsă |

Semne de fragilitate (analiză făcută după rulare, nu schimbă criteriile):
- Pe EUR, fără cele mai bune 3 tranzacții, ambele candidate sunt pe pierdere (Trend -80 €, Breakout -46 €).
- Pe EUR, câștigul vine din 2024; în 2025: Trend -15 €, Breakout +22 €. Pe EUR sunt doar 27 și 43 de tranzacții.
- USDT 2022: ambele pierd (-112 € și -67 €). Cu opririle active, ambele ar fi intrat în pauza de 10% în 2022.
- 60-70% din ieșiri sunt prin stop-loss.
- Repere EUR: cumpără și ține +21,8% (scădere 50%), 50% investit +10,9% (32%). USDT: +56,9% (79%), DCA +74,1% (37%).
- Validarea 2026 H1 și testul final sunt neatinse. Detalii: rapoarte/etapa3c-4h.txt. Se reface cu TFS=4h lab/backtest.sh și lab/raport.sh (într-un folder de rezultate gol).

## 2026-12-27 - Etapa 4a: validare pe 2026 H1 (TrendEMA și BreakoutDonchian, 4h)
Aprobată de utilizator. Stabilit ÎNAINTE de rulare:
- Date nefolosite: BTC/EUR și ETH/EUR, 1 ianuarie - 30 iunie 2026. Aceleași strategii, parametri, limite și costuri. O singură rulare.
- Trece, la cost de bază (0,25% pe parte): profit peste 0 și scădere maximă sub 15%. Sub 10 tranzacții: neconcludent (nu trece, nu se respinge).
- Profit 0 sau mai mic, cu cel puțin 10 tranzacții: respinsă. Nu se ajustează după rezultat.
- Cost dublu, fără cost și reperele: doar informativ.
- Separat: lookahead-analysis și recursive-analysis pe perioada de construire. Orice problemă de "privit în viitor" anulează rezultatul.
- Testul final (de la 1 iulie 2026) rămâne neatins.

Rezultat: ambele RESPINSE.
| 4h, 2026 H1, cost de bază | profit | scădere max | tranzacții | câștigătoare |
|---|---|---|---|---|
| TrendEMA | -1,2% | 3,9% | 11 | 18% |
| BreakoutDonchian | -6,8% | 7,4% | 19 | 11% |
- Pierd și fără costuri (-0,1% și -5,0%): semnalele nu au avut avantaj în această perioadă.
- Au pierdut mult mai puțin decât cumpără și ține (-38,5%), dar a nu face nimic ar fi dat 0%.
- lookahead-analysis (20 de semnale fiecare): fără probleme. recursive-analysis: ATR și SMA200 stabile; mediile EMA calculate în semnale nu sunt verificate de această unealtă.
- Semnele de fragilitate de la 3c s-au confirmat. 2026 H1 este acum folosită: nu mai poate servi ca validare curată. Testul final rămâne neatins.
- Detalii: rapoarte/etapa4a-validare.txt. Se reface cu OUT=backtest_results_val SETS=val TFS=4h lab/backtest.sh.

## 2026-12-27 - Etapa 3d: trend lent săptămânal (idee nouă)
Aprobat de utilizator, inclusiv limitele de risc schimbate DOAR pentru acest test. Stabilit ÎNAINTE de descărcare și rulare:
- Regula (BTC și ETH separat): după închiderea de duminică (UTC), dacă închiderea săptămânii e peste media ultimelor 20 de închideri săptămânale, cumpără sau păstrează; altfel vinde. Execuție luni.
- 20% din capital pe monedă, stop de urgență 20% (în loc de risc 0,5% și stop 1-3%). Restul regulilor rămân.
- Date: BTC/USDT și ETH/USDT, lumânări zilnice, până la 31 decembrie 2020. Dacă datele încep după 1 ianuarie 2019, ideea rămâne netestată.
- O singură rulare, fără reglaje. Cost 0,25% pe parte.
- Trece numai dacă: profit peste 0 ȘI scădere maximă sub jumătate din cea a reperului "cumpără și ține 40% (20% + 20%)". Scăderea se măsoară zi de zi, cu pozițiile deschise.
- Dacă trece: e doar candidată.
- Limite: perioada nu a fost folosită în teste, dar istoria crypto din 2018-2020 e cunoscută public; vor fi puține tranzacții.

Rezultat: NU TRECE (scăderea). Respinsă după criteriile scrise.
| 10 iun 2018 - 31 dec 2020, USDT | profit | scădere max (zilnic) |
|---|---|---|
| Trend săptămânal | +143,6% | 30,3% |
| Cumpără și ține 40% | +61,7% | 28,6% |
- Cerut: scădere sub 14,3%. Profitul e mai mare decât reperul, dar scăderea nu e mai mică.
- Doar 8 tranzacții; câștigul vine mai ales din pozițiile din 2020, închise forțat la final (+223%, +307%). O poziție oprită de stopul de urgență (martie 2020).
- Scăderea de 30,3% (iun 2019 - apr 2020) depășește și pragul de oprire de 15% al proiectului.
- lookahead-analysis (6 semnale): fără probleme.
- Nu se reglează după rezultat. Detalii: rapoarte/etapa3d-saptamanal.txt; se reface cu lab/test_saptamanal.sh (date: TF=1d, 20170101- USDT, --prepend).

## 2026-12-27 - Demonstrație: levier (aproximativ, fără criterii, nu e validare)
Cerută de utilizator. Numai calcul pe tranzacții deja simulate; regula "fără levier" rămâne pentru robot.
- Levierul mărește câștigul în perioadele bune și pierderea în cele rele; nu transformă un robot slab în unul bun.
- Tot contul, 10x: Spargere 4h 1.000 -> 357 (2021-24, scădere 99%) și -> 96 (2026 H1). Revenire 4h -> 0.
- Unele combinații arată sume uriașe (săptămânal 3x -> 30.574), pe o singură perioadă favorabilă.
- Scăderile sunt subestimate (doar după tranzacții închise). Detalii: rapoarte/levier.txt, lab/levier.py.

## 2026-12-27 - Semnale pe telefon (joacă, bani virtuali)
- Cerute de utilizator, pentru paper trading în TradingView. Nu sunt strategii aprobate: TrendEMA și Breakout 4h au picat la validarea 2026 H1.
- lab/semnale.py + .github/workflows/semnale.yml: la 4 ore, mesaj pe Telegram doar la semnal. Nu trimite ordine, nu are chei de bursă.
- Verificat: pe 2026 H1 dă aceleași intrări ca Freqtrade (11/11 și 19/19).
- Îmbunătățit: recuperează semnale ratate (24 h), sumă și stop în mesaj, rezumat zilnic, scorul robotului de la 27.12.2026. Teste: tests/test_semnale.py.
- Pus pe main; OKX răspunde de pe GitHub; trimiterea pe Telegram verificată (rulare manuală reușită).
- Observat: GitHub sare rulări programate (2 în circa 20 de ore, în loc de 5), deci semnalele pot întârzia.

## 2026-12-27 - Panou într-un singur fișier
- app/panou.html: prețuri live, semnalele robotului, cumpărare/vânzare cu bani virtuali, scor tu contra robot. Fără chei, nu trimite ordine.
- Verificat: aceleași semnale ca lab/semnale.py; butoanele merg (cu date de la bursă puse în browser de test). Verificat: utilizatorul l-a deschis și arată prețuri live.
- Verificarea e din oră în oră (înainte la 4 ore), circa 720 din 2.000 de minute gratuite pe lună.
- Panou: sincronizare prin Telegram CloudStorage când e deschis din bot (testat cu Telegram simulat, nu pe dispozitive reale).
- Panoul e public: https://eusebiu12355.github.io/trading-panou/ (repo trading-panou); buton "Panou" adăugat în botul Telegram. Sincronizarea pe dispozitive reale: neverificată.
- Panou: fila cu graficul TradingView (widget oficial, doar de privit). Testat cu widget înlocuit; cel real îl vede utilizatorul.
- Cerut de utilizator: scos contul manual, sincronizarea și TradingView; panoul arată doar robotul. Mesajele Telegram rescrise în vorbe simple.

## 2026-12-28 - Clasament pe ritmuri (informativ, cerut de utilizator)
- Toate cele 3 reguli pe 15m, 1h, 4h, și pe 2026 H1: toate cele 9 sunt pe minus (-1% până la -39%). Detalii: rapoarte/clasament-2026h1.txt.
- Cu cât ritmul e mai des, cu atât pierderea e mai mare. Testul final rămâne neatins.

## 2026-12-28 - Etapa 3e: revenire Fibonacci pe 4h
Cerută de utilizator. Stabilit ÎNAINTE de rulare:
- Regula (user_data/strategies/FibRevenire.py): maxim și minim pe ultimele 48 de lumânări, minimul înaintea maximului. Intrare: coborârea din ultimele 6 lumânări a ajuns între 38,2% și 61,8% din urcare, apoi închidere peste maximul lumânării anterioare. Ieșire: închidere la vechiul maxim sau sub 78,6%. Stop-ul obișnuit de 1-3% rămâne.
- Aceleași limite, costuri și perioadă de construire ca la 3c. O singură încercare, fără ajustări.
- Trece, la 0,25% pe parte: profit peste 0 pe EUR și pe USDT, scădere sub 15% pe fiecare, cel puțin 100 de tranzacții pe EUR+USDT.
- Dacă pică: respinsă. Dacă trece: doar candidată; validarea 2026 H1 se face separat.
- Limite știute: a patra rundă pe aceeași perioadă (risc de noroc); stop-ul de 1-3% va ieși probabil înaintea nivelului de 78,6%.

Rezultat: RESPINSĂ. EUR -2,4% (scădere 5,2%), USDT -14,8% (17,7%), 260 de tranzacții. Fără costuri: +4,2% și +1,5%, deci avantajul nu acoperă comisioanele. Nu se rulează validarea. Detalii: rapoarte/etapa3e-fibonacci.txt.

## 2026-12-28 - Etapa 3f: cele mai puternice monede (idee nouă 2)
Cerută de utilizator. Stabilit ÎNAINTE de descărcare și rulare:
- Regula (lab/test_momentum.py): 10 monede (BTC ETH SOL XRP ADA DOGE LTC LINK DOT AVAX). În prima zi a lunii, clasament după creșterea din ultimele 90 de zile închise; se țin primele 3, numai dacă au crescut. Execuție la deschiderea zilei.
- Numai pentru acest test, simulat: 10% din capital pe monedă (30% în total), stop de urgență 20% (în loc de risc 0,5% și stop 1-3%, maximum 2 poziții).
- Date: zilnice OKX, perechi USDT, 2021-2025. 2026 nu se descarcă.
- Trece, la 0,25% pe parte: profit peste 0, scădere maximă zilnică sub 15%, și profit peste reperul "cumpără și ține 30% din aceleași monede". O singură rulare, fără reglaje.
- Limite: monedele sunt alese azi dintre cele care au supraviețuit (rezultatul iese prea frumos); USDT, nu euro.

Rezultat: NU TRECE, respinsă. +180,8% în 2021-2025, scădere maximă 53,5% (cerut sub 15%), reper +361,4% (scădere 82,6%), 73 de tranzacții. Pe ani: 2021 +127%, 2022 -24%, 2023 +55%, 2024 +16%, 2025 -10%. 2026 neatins. Detalii: rapoarte/etapa3f-momentum.txt.

## 2026-12-28 - Etapa 3g și test binare (cerute de utilizator)
Stabilit ÎNAINTE de rulare, o singură dată fiecare:
- 3g (lab/test_saptamanal_mic.py): regula de la 3d, neschimbată, cu 10% pe monedă în loc de 20%, pe 2021-2025 (nefolosit la 3d). Trece: profit peste 0, scădere maximă sub 15% și sub jumătate din cea a reperului "cumpără și ține 20%".
- Binare (lab/test_binare.py): 5 reguli simple pe BTC, lumânări de 1 minut, nov-dec 2025, pariu pe 2 minute, plată 92%. O regulă "ar merge" doar dacă ghicește peste 52,1% în AMBELE luni. Piață reală, nu prețurile OTC ale platformelor.
Rezultat 3g: NU TRECE. +39,6%, scădere 20,5% (cerut sub 15% și sub 20,3%), 26 de tranzacții; reper +50,3% (scădere 40,6%).
Rezultat binare: 4 reguli sub 52,1%. "RSI 30/70" trece nota: 52,8% (nov), 55,0% (dec). Este 1 din 5 reguli, deci poate fi noroc.
Verificare suplimentară, stabilită ÎNAINTE de rulare: aceeași regulă pe sep și oct 2025; ca să rămână în picioare trebuie peste 52,1% în ambele. Informativ: cu pariu pus cu 1 minut mai târziu.
Rezultat verificare: pe loc 52,3% (sep), 54,3% (oct), 53,1% (nov), 55,0% (dec): rămâne peste 52,1% în sep și oct. Cu 1 minut întârziere: 52,8 / 53,9 / 51,7 / 53,4%. Avantaj mic, doar pe piața reală BTC din 2025; nu spune nimic despre prețurile OTC. Nu e strategie aprobată, fără bani reali. Toate cele 3 idei noi au picat: căutarea se oprește, cum s-a stabilit.

## 2026-12-28 - Etapa 3h: regula "lumânare de elan" 4h (video TradeIQ, adus de utilizator)
Peste limita de 3 idei, pentru că e o regulă concretă de verificat. Stabilit ÎNAINTE de rulare (lab/test_video.py):
- Intrare: lumânare de cel puțin 2 x ATR14, închisă în sfertul de sus, peste maximul ultimelor 20, peste EMA200; cumpără la deschiderea următoare. Stop 1,5 x ATR. Ieșire: lumânarea de elan opusă (inclusiv sub minimul ultimelor 20; varianta fără această condiție e doar informativă).
- BTC ETH SOL BNB XRP, USDT, OKX. Limitele proiectului: risc 0,5%, max 25% pe poziție, 2 poziții.
- Trece, la 0,25% pe parte: 2021-2025 profit peste 0, scădere sub 15%, cel puțin 100 de tranzacții, ȘI profit peste 0 în ian-iun 2026. O singură rulare.
- Limite: autorul spune că a încercat sute de setări; aurul și EUR/USD din video nu le avem; monede care au supraviețuit.

Rezultat: NU TRECE. 2021-2025: +165,8%, scădere 17,1% (cerut sub 15%), 165 de tranzacții, 19% câștigate, PF 2,70. Ian-iun 2026: -7,7%, 21 de tranzacții. Cea mai bună pe trecut de până acum, dar pică pe ambele condiții. Sensibilă: fără condiția de spargere la ieșire, profitul scade la +38,8%. Detalii: rapoarte/etapa3h-video.txt.
- 2026-12-28: al treilea robot, Elan (regula din 3h), pe bani de joacă, alături de Trend și Spargere; fiecare cu scorul lui, numai BTC și ETH în EUR (testul a fost pe 5 monede în USDT). Urmărire înainte, nu strategie aprobată.
- 2026-12-28: al patrulea robot, Forex (regula Trend pe EUR/USD și GBP/USD, Kraken), pe bani de joacă. NETESTAT pe istoric. Scorul lui e corect doar circa 87 de zile (Kraken dă 720 de lumânări); al celorlalți circa 4 luni.

## 2026-12-28 - Aur + robot care învață (cerut de utilizator)
Stabilit ÎNAINTE de rulare (rapoarte/criterii_aur.md, lab/test_aur.py): XAUT-USDT 2023-2026, spargerea rezistenței (A) și aceeași regulă plus o regresie refăcută lunar din semnalele ei trecute (B), 15m și 4h.
Rezultat: B RESPINS pe ambele. 15m, cost 0,25%: A -94,5% (2220 tranzacții), B nu ia niciun semnal. 4h: A -1,1% (96), B -0,6% (13). La cost 0,10%, 4h: A +6,2%, B +2,5%; 15m: A -70,7%. Cumpără-și-ține aur: +95% / +74%.
Fără taxe (verificare în plus): 15m -17,1%, 4h +9,9%. Învățarea nu creează câștig; aici doar ia mai puține semnale. Nu s-a testat aur la broker (costuri și levier diferite). Detalii: rapoarte/test_aur.md.
- 2026-12-28: al cincilea jucător, agentul AI (Claude hotărăște o dată pe zi, BTC și ETH în EUR, bani de joacă, lab/agent.py). Cerut de utilizator. Experiment înainte, nu strategie aprobată; în 3 luni deciziile vor fi puține, deci un plus poate fi noroc.

## 2026-12-28 - Cele 3 tipare din videoul readthecandles (cerut de utilizator)
Stabilit ÎNAINTE de rulare (rapoarte/criterii_tipare.md, lab/test_tipare.py): pauza din trend, spargere și retestare, păcăleala de sub podea; BTC și ETH în USDT, 1h, 2021 - iun 2026; țintă 2R.
Rezultat: toate RESPINSE. La 0,25% pe parte, 2021-2025: -73,3% / -37,0% / -14,4%; 2026 H1 toate negative. Câștigate 31-36% (la țintă 2R pragul fără taxe e 33%). Fără taxe: cam zero (-0,06R, -0,02R, +0,10R); taxele iau 0,3-0,5R pe tranzacție. Traducerea în reguli e a noastră. Detalii: rapoarte/test_tipare.md.
- 2026-12-28: agentul AI trece, de la decizia din 29.12, la 3 pași (video hyperbolic.ai, cerut de utilizator): grafic (peste media de 200 de zile care urcă, impuls pe 3 luni revenit aproape de zero), știri de pe net, decizie. Netestat pe istoric; urmărire înainte. Este schimbarea acestei săptămâni.

## 2026-12-29 - robot_demo.py adus de utilizator (spargere 48/24, toți banii, fără stop)
Test pe trecut, regula neschimbată (lab/test_demo15.py), BTC și ETH în USDT (OKX), 2024-01 - 2026-06, 1000 pe monedă, cost 0,12% ca în fișier.
15m: BTC 1000 -> 234, ETH 1000 -> 317 (cumperi și ții: 1375 / 683); 1258 și 1196 operațiuni. La 0,25%: 45 / 67. RESPINS.
1h: BTC 940, ETH 1120 (ții: 1299 / 666), scădere 43-52%; la 0,25%: 648 / 790. Nu e convingător. Neadăugat la roboți.
- 2026-12-29: la cererea utilizatorului, agentul AI trece din 30.12 la 3 decizii pe zi pe graficul de 4 ore (fără condiția mediei de 200 de zile), ca să se miște mai des. Netestat; mai multe taxe; a doua schimbare în aceeași săptămână, peste regulă.
- 2026-12-29: robotul "Rapid" (15m, RSI sub 30 cumpără, peste 55 / -2% / 24h vinde). PICAT: 2000 -> 208 cu taxă 0,12% (1073 fără taxă), doar ții 2059, 1,5 tranzacții pe zi (BTC/ETH-USDT 2024-01..2026-06). Pornit pe joacă la cererea utilizatorului, ca să vadă tranzacții. A doua/a treia schimbare în aceeași săptămână, peste regulă.
- 2026-12-30: binare și forex cu levier, criterii în rapoarte/criterii_binar_levier.md. Binare: benzi Bollinger 15m TRECE pe hârtie (57,4% pe nevăzut, prag 55,6%; preț de intrare exact la închidere, neverificat la broker; interzise în UE). Levier: PICAT (cea mai bună, revenire RSI, 10.000 -> 7.529 la x10 pe nevăzut; x30 2.870). Ambele pornite doar pe joacă.
- 2026-12-30: simulare mai severă la cererea utilizatorului: 15min și Rapid cu cost 0,25% pe parte (nu 0,12%), și pentru trecutul lor pe joacă; binarul cere o mișcare de peste 0,02%. Cu preț mai prost binarul cade: 0,01% -> 55,9% ghicite, 0,02% -> 54,0% (PICAT), 0,05% -> 48,0%. Panoul arată fiecare tranzacție cu plus/minus și soldul.
- 2026-12-31: la cererea utilizatorului (vrea multe tranzacții), Forex (4h) și Levier (zilnic) trec pe 15m, revenire la medie cu benzi Bollinger. Netestat. Levierul vechi se închide cu 9.713 $ din 10.000 (pierderea rămâne); Forex nu avea tranzacții. Arhivă de lumânări în agent/fx15.json (completată de sarcina agentului).
- 2026-12-31: buget egal de 10.000 la toți roboții de joacă (15min, Rapid și Binar erau pe 2.000; rezultatele lor se înmulțesc cu 5, procentele rămân). Levier rămâne la 10.000 cu pierderea veche.
- 2026-12-31: robot nou "Turbo" (SOL-EUR, 15m, sub banda Bollinger cumpără, la medie vinde), la cererea utilizatorului (o monedă rapidă). PICAT: cu cost 0,25% 10.000 -> 1 pe SOL-USDT 2024-01..2026-06 (fără cost 12.620, doar ții 7.076). Panoul: cursa roboților și grafic pe tot parcursul.
- 2026-12-31: panou: carduri cu linia fiecărui robot (în locul barelor) și ecran "Live" (scalping 1m pe BTC/ETH, urcare și coborâre, ultimele 24h, numai în panou), arată rezultatul fără taxe și cu 0,10% pe parte. Netestat; nu intră în cursă.
- 2026-12-31: ecranul "Live" trecut de pe 1m pe 5m, la cererea utilizatorului (aceleași reguli; ieșirea după 15 lumânări = 75 min).
- 2026-12-31: bugetul ecranului "Live" resetat la 10.000, la cererea utilizatorului; totalul se adună de la resetare (nu mai e fereastră de 24h).
- 2027-01-01: agentul AI redus de la 3 decizii la una pe zi (10:37), la cererea utilizatorului, ca să consume mai puțin.
- 2027-01-01: agentul AI mutat într-o conversație separată, scurtă (sarcina veche dezactivată), ca să consume mai puțin.

## 2027-01-02 - Crypto Quant Lab: V2.6 auditat, V2.7 și V2.8 (cerute de utilizator)
Detalii: rapoarte/v27/RAPORT.md, criterii scrise înainte: rapoarte/criterii_v27.md. V2.6 se reface (2.054 USD), dar trăiește din execuția maker; la piață pierde (603).
V2.7 (4 familii, 787 de perpetuale): NU TRECE, +13,7% pe test, Sharpe 0,82. V2.8 (puternice contra slabe): candidat, +0,073% pe zi 2021-2026H1, ales după test, neconfirmat.
Ținta 0,1% pe zi neatinsă, 1% pe zi nerealistă. Confirmarea V2.8 pe iul-dec 2026 așteaptă acordul utilizatorului.

Confirmare V2.8 pe iul-dec 2026 (acord utilizator, o singură rulare): RESPINS. -13,7%, scădere 18,5%, toate cele 6 luni pe minus. Costurile au fost doar 2,7%: a greșit direcția, nu taxele. Perioada păstrată e consumată pentru perpetuale; testul final EUR rămâne nerulat, dar piața din iul-dec 2026 e acum parțial cunoscută.

V2.9 (2027-01-02, cerută de utilizator): 8 combinații, aleasă TXF după regula scrisă înainte. +0,074% pe zi 2021-2026, dar scădere 40,5% și -1,9% pe iul-dec 2026. Nedovedită; numai urmărirea înainte pe bani de joacă (6 luni) contează. Nu e pornită.

V3.0 (2027-01-02, cerută de utilizator): RESPINSĂ, varianta aleasă pe 2021-2024 e mai slabă decât V2.9 pe 2025-2026. Rămâne V2.9b (V2.9 cu ordinele opuse anulate): +0,084% pe zi, scădere 39%, nedovedită. Levierul 1,5 trece de 0,1% pe zi pe hârtie, dar cu scădere de 53%.

## 2027-01-02 - Închideri și V2.9b pe joacă (cerute de utilizator)
Închiși, cu soldul din 10.000 la ora închiderii: Rapid 9.561, Turbo 9.688, Binar 8.700, 15min 9.933, Forex 9.997, Levier 9.686, Agent AI 9.942.
De ce: Rapid și Turbo pierd aproape tot pe trecut; 15min picat; Binar pică la cel mai mic preț mai prost și e interzis în UE; Levier picat; Forex e aceeași regulă fără levier, netestată, și avea nevoie zilnic de Claude pentru arhivă; agentul AI consumă usage, 22 de decizii fără niciun avantaj măsurabil (eșantion prea mic ca să fie dovadă).
Rămân: Trend, Spargere, Elan (au mers pe anii lungi, au picat pe 2026 H1; nu costă nimic).
Ecranul Live (scalping 5m) închis și el, la cererea utilizatorului: 10.000 -> 8.781 în nici două zile, 81 de tranzacții; pierdea și fără taxe (9.542).
V2.9b: lab/v29b.py, criterii în rapoarte/criterii_v29b.md. Repetiție pe 23-31 dec 2026, date deja văzute, nu se numără: 1.000 -> 1.020,50 (backtest la închidere: 1.030). Ponderile sunt identice cu backtestul.
Finanțarea zilnică e refăcută din primă: corelație 0,999 pe 20 de monede în noiembrie, 0,97 pe toate în decembrie; BNB reparat (fără dobândă).

## 2027-01-02 - V3.1: 12 idei noi (cerută explicit de utilizator, deși căutarea pe trecut era oprită)
RESPINSĂ după regula scrisă înainte: +0,118% pe zi pe 2021-2026 fără levier (13.257 din 1.000), dar scădere mai mare decât V2.9b pe 2025-2026 (21,3% față de 16,1%) și -10,9% pe iul-dec 2026. 10 idei din 12 nu au trecut de intrare.
Ambele versiuni depind de câteva monede: fără cele mai bune 10, V2.9b rămâne la 1.190 și V3.1 la 1.481. V2.9b de pe joacă nu s-a schimbat.

## 2027-01-02 - V3.2: robotul își alege singur regulile, lunar (cerută de utilizator)
RESPINSĂ în ambele variante: 1.516 și 1.771 din 1.000 pe 2022-2026, față de 2.777 la V2.9b, cu scădere mai mare. Alegerea cinstită, numai din trecut, dă cam jumătate: cifrele V2.9b sunt probabil umflate de faptul că au fost alese după. Datele noi (presiune de cumpărare, mărimea tranzacțiilor) nu au adus un avantaj.

## 2027-01-02 - V3.3: V2.9b plus piețele clasice (cerută de utilizator)
ACCEPTATĂ după regula scrisă înainte: 3.211 din 1.000 pe 2021-2026 (+0,053% pe zi), scădere 25,5% în loc de 38,9%, Sharpe mai bun. Câștigă mai puțin decât V2.9b, dar mai liniștit. Partea clasică a trecut pe ani nevăzuți (2019-2026); partea crypto rămâne nedovedită. Iul-dec 2026: -4,9%. Nepornită.

## 2027-01-02 - V3.4: ordine la preț fix în loc de piață (cerută de utilizator)
NU TRECE, la limită: economie 0,017% din rulaj (cerut 0,02%), interval care include zero. Nici măcar execuția perfectă n-ar duce V2.9b clar peste 0,1% pe zi (0,100%). Execuția nu se schimbă.

## 2027-01-02 - V3.5: V2.9b plus acțiuni americane cu frână (cerută de utilizator)
RESPINSĂ: pe anii neatinși 1987-2005 scade 39,9% (permis sub 35%), iar pe 2025-2026 e mai slabă decât V3.3. Sold 3.649 din 1.000 pe 2021-2026, față de 3.211 la V3.3. Frâna taie scăderea indicilor de la 69% la 40%, dar nu destul.
