# Plan

## Bursa: OKX EU (propunere)

| | OKX EU | Kraken |
|---|---|---|
| Autorizare MiCA | Malta | Irlanda |
| Acoperire declarată | 30 de țări SEE | 30 de țări SEE |
| Freqtrade | suportat oficial, `myokx` | suportat oficial, `kraken` |
| Comision mic volum (maker / taker) | surse diferite: 0,08/0,10% sau 0,10/0,20% | 0,40/0,80% (blog Kraken, iulie 2026) |
| Istoric lumânări | prin API, câte 100 | doar 720 prin API; restul din tranzacții, lent |

Motivul principal este comisionul: la day trading se plătește la fiecare intrare și ieșire.
Neconfirmat: menționarea explicită a României și comisionul exact. Se verifică la deschiderea contului.

## Perechi și date (verificate prin API pe 2026-12-25)
- Perechi propuse: BTC/EUR și ETH/EUR. Diferența cumpărare-vânzare la verificare: sub 0,02%.
- BTC/USDC și ETH/USDC sunt mai lichide, dar listate abia din august 2025 și adaugă risc euro-dolar.
- Istoric EUR din noiembrie 2023, dar cu multe lumânări goale până în iulie 2024 (eșantion).
- Date principale: EUR din august 2024, circa 2 ani și 4 luni. Includ scăderea BTC de la circa 101.000 (iulie 2025) la circa 46.000 EUR (decembrie 2026).
- Test suplimentar de rezistență: BTC/USDT și ETH/USDT, cu scăderea din 2022. Doar pentru test, nu pentru tranzacționare.

## Costuri în backtest
- Comision 0,20% pe parte (varianta mai scumpă din surse) + slippage 0,05% pe parte.
- Total circa 0,50% pentru o tranzacție completă. Test suplimentar cu slippage dublu.

## Limite de risc (propunere)

| Limită | Valoare | De ce |
|---|---|---|
| Capital virtual | 1.000 EUR | apropiat de o sumă mică reală |
| Risc pe tranzacție | 0,5% (5 EUR) | 10 pierderi la rând înseamnă circa 5% |
| Stop-loss | după volatilitate, maximum 3% | obligatoriu la fiecare poziție |
| Mărimea poziției | risc / stop, maximum 25% din capital | la stop 3% rezultă circa 167 EUR |
| Poziții simultane | 2 | BTC și ETH se mișcă des împreună |
| Pierdere maximă pe zi | 2% | fără intrări noi până a doua zi |
| Scădere totală 10% | pauză și revizie | înainte de limita ta |
| Scădere totală 15% | oprire | criteriul din etapa 7 |

Stop-loss-ul poate fi depășit la mișcări bruște: limitele reduc riscul, nu îl elimină.

## Structură
- `user_data/strategies/` strategiile; `user_data/config.json` fără secrete
- `lab/` scripturi de date, backtest și rapoarte; riscul și baza strategiilor sunt în `user_data/strategies/`
- `tests/` teste pentru codul nostru

## Etape
0. Verificare, plan, documente
1. Freqtrade dry-run și panou
2. Date istorice, minimum 2 ani, cu perioade de scădere
3. Trend, revenire la medie, breakout; comparate cu buy-and-hold și DCA
4. Validare pe date nefolosite, lookahead-analysis, recursive-analysis
5. Dry-run live cu Telegram, minimum 3 luni
6. Revizie săptămânală, o singură schimbare
7. Bani reali doar cu: peste 100 de tranzacții, profit după costuri, scădere sub 15%, comparație bună cu reperele

## Împărțirea datelor
- Construire: august 2024 - decembrie 2025.
- Validare: ianuarie - iunie 2026.
- Test final: de la 1 iulie 2026. Se folosește o singură dată, la etapa 4. Lipsește din `user_data/data/lucru/`, folderul pentru etapa 3.
- Rezistență: BTC/USDT și ETH/USDT din ianuarie 2021.
- Limită: prețurile lunare din perioada finală au fost deja văzute la etapa 0, deci testul final nu este complet orb. Dovada cea mai curată rămâne dry-run-ul din etapa 5.

## Lichiditate
Pe perechile EUR, multe lumânări de 15m nu au nicio tranzacție între septembrie 2025 și aprilie 2026 (maximum 20% la ETH, ianuarie 2026).
La etapa 3: fără intrări pe lumânări cu volum zero și test cu slippage dublu.

## Unde rulează
- Sesiunea cloud: cod, backtesting, teste. Este temporară, deci codul se salvează în git.
- Etapa 5: are nevoie de un calculator pornit permanent sau de un server mic (cost, se aprobă separat).
