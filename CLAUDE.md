# trading-lab

Sistem de trading crypto, întâi simulat. Utilizator începător: explicații scurte, simple, în română.

## Reguli care nu se încalcă
- Doar `dry_run: true`. Bani reali numai la cererea explicită a utilizatorului și după criteriile etapei 7.
- Nu cere și nu afișa chei, parole, token-uri. Utilizatorul le pune în fișiere locale excluse din git.
- Chei API fără drept de retragere.
- Cere voie înainte de instalări sau costuri.
- Oprește-te după fiecare etapă și arată rezultatul.
- Fii obiectiv: o strategie care nu merge se respinge și se notează în JURNAL.md.

## Decizii
- Motor: Freqtrade `stable` în Docker. Spot, fără levier, BTC și ETH, 15m și 1h.
- Bursă propusă: OKX EU (id Freqtrade `myokx`). Rezervă: Kraken. De confirmat de utilizator.
- Perechi propuse: BTC/EUR, ETH/EUR; date bune din august 2024. USDT (din 2021) doar ca test de rezistență.
- Limite de risc: propuse în PLAN.md, de confirmat de utilizator.

## Lucru eficient
- Citește doar fișierele necesare; rezumă log-urile prin scripturi.
- Sonnet pentru lucrul obișnuit; Opus la arhitectură, validarea strategiei, înainte de bani reali.
- O singură schimbare testată pe săptămână.

## Stare
Etapa 0 terminată; se așteaptă confirmarea bursei, a limitelor și acordul pentru instalare (etapa 1). Vezi PLAN.md (plan, risc) și JURNAL.md (istoric).
