# V2.7: reguli stabilite ÎNAINTE de rulare (2027-01-02)

Codul V0.7-V2.6 nu există în repository, deci V2.7 e o cercetare nouă, nu o continuare a codului.
Cerută explicit de utilizator, peste nota "căutarea de reguli noi e oprită".

## Date
Binance USDT-M perpetual (arhiva oficială), lumânări de 1 zi pentru TOATE contractele, inclusiv cele delistate, plus
finanțarea reală; 1 oră pentru BTC și ETH. 2020-10 - 2026-06. Nimic după 2026-07-01 nu se descarcă (test final păstrat).
Universul se alege în fiecare zi după volumul din ultimele 30 de zile, cu ce se știa atunci.

## Perioade
- Antrenare 2021-01 - 2023-12: aici se aleg setările.
- Validare 2024-01 - 2025-06: aici se aleg familiile.
- Test 2025-07 - 2026-06: o singură privire, la sfârșit.

## Costuri (pe fiecare execuție)
Kraken Pro Derivatives taker 0,05% + alunecare 0,02% (BTC, ETH) sau 0,05% (altele). Finanțare reală. Stres: costuri x2.
Ordine maker nu se presupun executate. Fără levier: suma pozițiilor cel mult 100% din cont. Tot contul se reinvestește.

## Familii (număr fix de variante)
1. T - trend pe fiecare monedă: 3 ferestre x (numai urcare / ambele) x (BTC+ETH / primele 10) = 12
2. X - cele mai puternice contra cele mai slabe, primele 20: 3 ferestre x (zilnic / săptămânal) = 6
3. R - revenire pe termen scurt, primele 20: 2
4. F - finanțare mică contra finanțare mare, primele 20: 3
5. I - în timpul zilei, 1h, BTC+ETH: spargere x3, revenire x3 = 6
6. C - bani pe finanțare fără direcție (spot cumpărat, perpetual vândut), BTC+ETH: 2
Total 31 de variante.

## Alegere
Din fiecare familie, varianta cu cel mai bun Sharpe net pe antrenare. Intră în V2.7 dacă Sharpe > 0,5 pe antrenare ȘI > 0,5
pe validare. Familiile rămase se combină la risc egal (volatilitate din ultimele 60 de zile), ținta 20% pe an, fără levier.

## Trece dacă, pe test
profit net > 0, scădere maximă < 20%, Sharpe > 1, profit și cu costuri x2. Ținta intermediară e atinsă numai dacă
randamentul geometric pe test e >= 0,1% pe zi. Se raportează și dacă pică.
