# Crypto Quant Lab: audit V2.6, V2.7, V2.8 (2027-01-02)

Totul e simulare. 0,1% pe zi = +44% pe an; 1% pe zi = de 38 de ori pe an.

## 1. Audit V2.6 (arhiva utilizatorului, lab/v26_audit.py)
Refăcut: 2.054 USD (original 2.053), 931 de tranzacții, scădere 25%. Ratele orare Kraken și predicțiile ETH lipsesc din arhivă.

| Execuție | Sold din 1.000 | % pe zi |
|---|---:|---:|
| Ca în V2.6 (toate intrările cu ordin limită, maker) | 2.054 | +0,066 |
| Umplere doar dacă prețul trece de limită cu 0,03% | 1.413 | +0,032 |
| Cu 0,05% | 1.032 | +0,003 |
| Totul la piață, 0,05% + 0,02% alunecare | 603 | -0,046 |

- Direcția nu e la întâmplare: 0 din 400 de variante cu direcții aleatoare o bat. Dar câștigul e cât costul execuției.
- Interval 90% pe zi: -0,003% .. +0,134%. Levier 1,5: aceeași calitate, scădere 36%.
- Variantele cu tranzacții dese pierd: ETH8 (4,9 pe zi) 1.000 -> 8 USD; ETHfast -> 156; ETHvote -> 401.

## 2. V2.7 (criterii scrise înainte: rapoarte/criterii_v27.md)
787 de perpetuale Binance, inclusiv delistate, finanțare reală, taker Kraken 0,05% + alunecare. 31 de variante în 6 familii;
au rămas 4: trend BTC/ETH, puternice contra slabe (X), finanțare (F), finanțare fără direcție (C).

Test iul 2025 - iun 2026, o singură rulare: +13,7%, +0,035% pe zi, scădere 14,5%, Sharpe 0,82 (BTC: -45%). Costuri x2: +8,7%.
**NU TRECE** (Sharpe cerut peste 1). Ținta de 0,1% neatinsă. Regulile rapide, pe 1 oră, au picat toate.

## 3. V2.8 (RESPINS la confirmare, vezi punctul 6; lab/v28.py)
Doar familia X, media ferestrelor 7/14/30 zile, primele 20 de monede, 5 cumpărate și 5 vândute, mărime după volatilitate 20%
pe an, fără levier. Aleasă DUPĂ ce s-a văzut testul V2.7, deci cifrele sunt optimiste.

| | 2021 - iun 2026 | 2024 - iun 2026 |
|---|---:|---:|
| Sold din 1.000 USD | 4.287 | 2.434 |
| Din preț | +2.828 | +1.107 |
| Din finanțare | +1.282 | +573 |
| Comision și alunecare | -823 | -246 |
| Profit net | +3.287 | +1.434 |
| % pe zi | +0,073 | +0,098 |
| Scădere maximă | 24,1% | 20,2% |
| Sharpe | 1,15 | 1,34 |

Pe ani: +44%, +3%, +18%, +7%, +87%, +21% (6 luni). Zile pe plus 51%. Luni pe plus 37 din 66. Cea mai lungă perioadă sub maxim: 282 de zile.
În jur de 13 ajustări de poziție pe zi, în fiecare zi.

Slăbiciuni: fără cele mai bune 10 monede -0,009% pe zi; fără cele mai bune 10 zile +0,027%; costuri x3 +0,027%; numai monede
aflate azi pe Kraken +0,050%. Vecinii (7 zile, primele 10) sunt mult mai slabi. La 1.000 USD pozițiile sunt mici (zeci de dolari).
Date Binance, nu Kraken; fără marjă și lichidări.

## 4. Ținta de 1% pe zi
La mărime ideală, creșterea zilnică maximă e Sharpe^2 / 2 / 365. 1% pe zi cere Sharpe 2,7 susținut, cu volatilitate 270% pe an.
Cel mai bun Sharpe de aici e 1,15-1,34. Levierul nu schimbă Sharpe-ul, deci nu duce acolo.

## 5. Confirmarea V2.8 (stabilită acum, înainte de a vedea datele)
iul - dec 2026, nedescărcat. O singură rulare a lab/v28.py, neschimbat. Trece dacă: profit net > 0, scădere < 15%, profit și cu
costuri x2. Apoi cel puțin 3 luni pe bani de joacă. Fără bani reali.

## 6. Rezultatul confirmării (2027-01-02, o singură rulare): V2.8 RESPINS
iul - dec 2026: 1.000 -> 862,70 USD (-13,7%), -0,080% pe zi, scădere 18,5%, Sharpe -1,02. Costuri x2: -16,2%. BTC în aceeași perioadă: -15,8%.
Preț -121,85, finanțare +12,00, costuri -27,45. Toate cele 6 luni pe minus; decembrie -8,0%.
Pică toate cele 3 criterii. Verificare: aceeași rulare dă 4.287 USD pentru 2021 - iun 2026, deci motorul e același.
Date: la primele 20 de monede nu lipsește finanțarea în nicio zi.
Observație, nu scuză: în primele 20 au intrat și contracte pe acțiuni (KORU, SOXS, SNDK). Regula înghețată nu le excludea.
Orice variantă nouă se poate dovedi de acum numai pe date viitoare; perioada păstrată e consumată.

## 7. V2.9 (criterii: rapoarte/criterii_v29.md; lab/v29.py): candidat, NEDOVEDIT
Numai cripto, 3 ferestre pe familie. 8 combinații, toate în v29.json. Aleasă după regulă: trend + puternice/slabe + finanțare (TXF).
2021-2026: 1.000 -> 5.068 USD, +0,074% pe zi, scădere 40,5%, Sharpe 1,22; costuri x2: +201%. Preț +2.572, finanțare +2.929, costuri -1.433.
Pe ani: +124, -36, +64, +25, +51, +14%. Iul-dec 2026: -1,9%. Ținta de 0,1% pe zi neatinsă (ar fi 8.934 USD).
Toate datele fuseseră văzute, deci nu e dovadă. Raport colorat: raport.html (lab/v29_raport.py).

## 8. V3.0 (criterii: rapoarte/criterii_v30.md; lab/v30.py): RESPINSĂ
Aleasă pe 2021-2024: ABC (Sharpe 1,80). Pe 2025-2026: +26,6%, Sharpe 0,64, scădere 21%, față de V2.9 +72,3%, Sharpe 1,04, scădere 16,3%. Pică regula.
Mărimea după volatilitate (C) și plafonul de risc (D) au stricat. Toate cele 5 trepte sunt în v30.json.

Treapta A (aceleași semnale, ordinele opuse se anulează) e numită V2.9b: 1.000 -> 6.342 USD, +0,084% pe zi, scădere 39%, costuri 1.270.
Aleasă după ce s-au văzut cifrele; 2025-2026 nu e confirmare. Costuri x2: 4.108. O zi întârziere: 4.554. Iul-dec 2026: -1,2%.
AB arată mai bine pe total (6.978), dar are -7,8% pe iul-dec 2026 și nu a fost aleasă de regulă.

V2.9b cu levier (informativ; fără chemări în marjă și fără impactul mărimii ordinelor):

| Levier | Sold | % pe zi | Scădere | 2022 | iul-dec 2026 |
|---|---:|---:|---:|---:|---:|
| 1 | 6.342 | 0,084 | 39% | -34% | -1,2% |
| 1,5 | 14.024 | 0,121 | 53% | -48% | -2,8% |
| 2 | 28.547 | 0,153 | 64% | -58% | -5,1% |
| 3 | 92.919 | 0,207 | 79% | -74% | -11,4% |

## 9. V3.1 (criterii: rapoarte/criterii_v31.md; lab/v31.py, lab/v31_rezistenta.py): RESPINSĂ
12 idei noi, toate în v31.json. 10 nu au intrat: volatilitate mică, contra loteriei, contra exploziei de volum, impuls fără BTC, contra asimetriei,
finanțare în scădere, vechi contra noi, contra listărilor noi, BTC contra restului, inversare lungă.
Au intrat H (aproape de maxim, Sharpe 1,41) și XV (impuls/volatilitate, 0,94); pragul norocului pentru 12 încercări era 0,83.

| 1.000 USD | V2.9b | V3.1 |
|---|---:|---:|
| Sold 2021-2026 | 6.342 | 13.257 |
| Comision și alunecare | 1.270 | 2.628 |
| % pe zi | 0,084 | 0,118 |
| Scădere totală / 2025-2026 | 38,9% / 16,1% | 34,5% / 21,3% |
| Sharpe 2025-2026 | 1,14 | 1,30 |
| iul-dec 2026 | -1,2% | -10,9% |

Pică regula: scăderea pe 2025-2026 e mai mare. H singură pierde pe 2025-2026 (-0,104% pe zi). La același risc ca V2.9b: 8.928 USD, scădere 2025-2026 18%, tot peste.
O zi întârziere: 8.117. Costuri x3: 4.416. Fără cele mai bune 10 monede: 1.481 (V2.9b: 1.190). Ferestrele vecine (XV 14/60, H 60/180) dau 10.929-17.153.
"Numai +XV" arată mai bine (10.433; iul-dec -1,4%), dar e ales după ce s-au văzut cifrele, deci nu se acceptă.

## 10. V3.2 (criterii: rapoarte/criterii_v32.md; lab/v32.py, lab/v32_date.py): RESPINSĂ, ambele variante
Robotul alege lunar din 18 familii, numai după ultimele 365 de zile. Trei familii noi: presiune de cumpărare, mărimea tranzacțiilor, impuls confirmat.

| 1.000 USD, 2022-2026 | V2.9b | V3.2a | V3.2b (max. 5% pe monedă) |
|---|---:|---:|---:|
| Sold | 2.777 | 1.516 | 1.771 |
| Comision și alunecare | 510 | 513 | 469 |
| % pe zi | 0,056 | 0,023 | 0,031 |
| Scădere maximă | 37,7% | 47,0% | 39,1% |
| Sharpe | 0,92 | 0,42 | 0,57 |
| Costuri duble | 1.910 | 934 | 1.205 |
| iul-dec 2026 | -1,2% | -12,0% | -7,3% |

Lecția: când alegerea se face numai din trecut, randamentul e cam jumătate din al versiunii alese de noi după ce am văzut anii.
Fără cele mai bune 10 monede, toate pierd (734 / 285 / 418). Plafonul de 5% ajută puțin, nu rezolvă.

## 11. V3.3 (criterii: rapoarte/criterii_v33.md; lab/v33.py): ACCEPTATĂ după regula scrisă, nedovedită pe viitor
Jumătate V2.9b, jumătate trend pe 10 fonduri clasice (acțiuni, aur, argint, obligațiuni, materii prime, imobiliare).
Partea clasică, aleasă pe 2007-2018 (Sharpe 0,76), confirmată o singură dată pe 2019-2026: +76%, Sharpe 0,79, scădere 14,9%; costuri x2: +64%.
Doar ții SPY în aceeași perioadă: +225%, scădere 33,7%, Sharpe 0,86. Partea clasică e mai liniștită, nu mai bogată.

| 1.000 USD, 2021-2026 | V2.9b | V3.3 | V3.3 cu levier 1,65 |
|---|---:|---:|---:|
| Sold | 6.342 | 3.211 | 6.452 |
| % pe zi | 0,084 | 0,053 | 0,085 |
| Scădere maximă | 38,9% | 25,5% | 38,8% |
| Scădere 2025-2026 | 16,1% | 13,3% | 21,1% |
| Sharpe | 1,35 | 1,45 | 1,45 |
| iul-dec 2026 | -1,2% | -4,9% | -8,4% |

Levierul e informativ și fără dobândă la bani împrumutați, deci prea optimist. Partea crypto rămâne aleasă după fapt.
ETF-urile din SUA nu se pot cumpăra de obicei de persoane obișnuite din UE; pe bani reali ar trebui variante europene. Banii sunt calculați în lab/v33_bani.py.

## 12. V3.4, ordine răbdătoare (criterii: rapoarte/criterii_v34.md; lab/v34.py): NU TRECE, la limită
4.442 de ordine V2.9b din 300 de zile trase la sorți, prețuri la 5 minute. Aleasă pe prima jumătate: așteptare 1 oră.
Confirmare: cost 0,0777% în loc de 0,0946%; economie 0,017% (cerut peste 0,02%), interval 90% -0,010%..+0,039% (cerut peste zero).
94% din ordine s-ar executa la preț fix (pe jumătatea de alegere), dar restul sunt cele care fug și mănâncă mare parte din economie. 3 și 8 ore: mai slab.
Cu costul măsurat: V2.9b 6.854 în loc de 6.342, V3.3 3.340 în loc de 3.211. Ideal, toate maker fără ordine ratate: 8.930 și 3.818 (nerealist).

## 13. V3.5, acțiuni americane cu frână (criterii: rapoarte/criterii_v35.md; lab/v35.py): RESPINSĂ
Jumătate V2.9b, jumătate S&P 500 și Nasdaq-100, cu mărimea micșorată când piața e agitată (S1, aleasă pe 2007-2018; S2, cu media de 200, mai slabă).
Pe ani neatinși, 1987-2005, fără dividende: +459%, Sharpe 0,71, costuri x2 +444%, dar scădere 39,9% (permis: sub 35%). Doar ții indicii: +728%, scădere 69,3%.

| 1.000 USD, 2021-2026 | V2.9b | V3.3 | V3.5 |
|---|---:|---:|---:|
| Sold | 6.342 | 3.211 | 3.649 |
| % pe zi | 0,084 | 0,053 | 0,059 |
| Scădere maximă | 38,9% | 25,5% | 29,0% |
| % pe zi 2025-2026 | 0,084 | 0,057 | 0,054 |
| Sharpe 2025-2026 | 1,14 | 1,32 | 1,19 |
| iul-dec 2026 | -1,2% | -4,9% | -3,1% |

Pică de două ori: scăderea pe 1987-2005 și rezultatul pe 2025-2026, mai slab decât V3.3.
