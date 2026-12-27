# Rezumat (27 decembrie 2026)

**Concluzia:** nicio strategie testată nu a trecut toate verificările. Nu s-au folosit bani reali. Recomandare: oprim căutarea.

## Ce am construit
- Freqtrade 2026.11 în Docker, doar simulare (`dry_run`), cu panou local protejat cu parolă.
- Date de la OKX EU, verificate. Perioada de după 1 iulie 2026 pusă deoparte pentru testul final.
- Limite de risc programate și testate.

## Ce am testat
Profit după costuri (0,25% pe parte). Criteriile de la 3b încolo au fost scrise înainte de rulare.

| Test | Rezultat | Verdict |
|---|---|---|
| Trend, revenire RSI, breakout pe 15m și 1h | toate cele 12 combinații pierd | respinse |
| Aceleași, cu filtru de trend mare | 0 din 12 trec | respinse |
| Revenire RSI pe 4h | EUR -6,0%, USDT -28,5% | respinsă |
| TrendEMA pe 4h, aug 2024 - dec 2025 și 2021 - iul 2024 | EUR +15,6%, USDT +76,3% | trece |
| Breakout pe 4h, aceleași perioade | EUR +14,1%, USDT +40,7% | trece |
| TrendEMA pe 4h, validare ian - iun 2026 | -1,2% | respinsă |
| Breakout pe 4h, validare ian - iun 2026 | -6,8% | respinsă |
| Trend săptămânal, iun 2018 - dec 2020 | +143,6%, scădere 30,3% (cerut sub 14,3%) | respins |

## Ce am învățat
- Pe 15m și 1h, avantajul dinaintea costurilor era prea mic ca să le acopere.
- Un rezultat bun pe perioada de construire nu garantează nimic: cele două de pe 4h au picat pe date noi.
- Profit mare nu înseamnă risc mic: trendul săptămânal a avut o scădere de 30%.
- Cu cât încerci mai multe idei pe aceleași date, cu atât crește șansa ca una să pară bună din noroc.

## Ce rămâne nefolosit
- Testul final (EUR, de la 1 iulie 2026). Prețurile lunare din el au fost văzute la etapa 0, deci nu e complet orb.
- Dry-run live de 3 luni și Telegram (etapa 5): nu au început.

## Dacă reluăm
1. Citește CLAUDE.md și JURNAL.md.
2. O idee nouă trebuie să aibă un motiv clar, iar criteriile se scriu înainte.
3. Dovada cea mai curată este un dry-run pe date viitoare.

Detalii: JURNAL.md și rapoarte/. Totul este pe ramura `claude/focused-knuth-okrnpi`, nu încă pe `main`.
