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
- Motor: Freqtrade 2026.11 în Docker (versiune fixată). Spot, fără levier, BTC și ETH, 15m și 1h.
- Bursă: OKX EU (id Freqtrade `myokx`), acceptată. Rezervă: Kraken.
- Perechi: BTC/EUR, ETH/EUR; date bune din august 2024. USDT (din 2021) doar ca test de rezistență.
- Limite de risc: în PLAN.md, acceptate. Active în config: 1.000 EUR virtuali, 167 EUR pe poziție, 2 poziții. De programat la etapa 3: mărime după stop, pierdere zilnică 2%, praguri 10% și 15%.

## Lucru eficient
- Citește doar fișierele necesare; rezumă log-urile prin scripturi.
- Sonnet pentru lucrul obișnuit; Opus la arhitectură, validarea strategiei, înainte de bani reali.
- O singură schimbare testată pe săptămână.

## Referințe
- `.claude/skills/freqtrade-*` (sursă externă, vezi SURSA.md): citește la etapele 3 și 4. CLAUDE.md are prioritate.

## Pornire
- Repository `Eusebiu12355/trading-lab` (PUBLIC la 2027-01-02, deci nimic personal în el), ramura `main`. Împinge după fiecare etapă.
- Sesiune nouă: datele nu sunt în git (`TF="15m 1h 4h"`: `CLOUD=1 lab/descarca.sh 20240801- BTC/EUR ETH/EUR`, `CLOUD=1 lab/descarca.sh 20210101- BTC/USDT ETH/USDT`, `TF=1d` cu 20231101- EUR și 20200101- USDT, apoi `lab/verifica.sh`); `.env` se face din `.env.example` (parola și cheia JWT completate, altfel nu pornește).
- Rețeaua mediului trebuie să permită `eea.okx.com` și `www.okx.com`.
- Pe calculator: `docker compose up -d`, panou la http://127.0.0.1:8080, parola în `.env`.
- În cloud: pornește `dockerd`, apoi `docker compose --project-directory . -f docker-compose.yml -f cloud/compose.yml up -d`.

## Date
- `lab/descarca.sh` (în cloud cu `CLOUD=1`), apoi `lab/verifica.sh`.
- Etapa 3 folosește doar `user_data/data/lucru` (`--datadir`). Nu te uita la `complet` sau `myokx` după 2026-07-01 până la testul final.

## Cod
- `user_data/strategies/`: `risk.py` (limite), `lab_base.py` (bază comună), 3 strategii.
- `lab/semnale.py` + `.github/workflows/semnale.yml`: roboți de joacă pe Telegram (pe 4h: Trend, Spargere, Elan), rulează de pe `main` din oră în oră (GitHub poate întârzia). Test: `tests/test_semnale.py`.
- `app/panou.html`: panou doar de privit, pentru robot (fără cumpărare manuală); logica repetă `lab/semnale.py`, deci se schimbă în ambele. Copie pentru telefon: `index.html` în repository-ul `Eusebiu12355/trading-panou` (de actualizat la fiecare schimbare). Panoul arată 10 jucători (carduri cu evoluția) și ecranul "Live" (scalping 5m, doar în panou); deciziile agentului le citește din `decizii.json` din `trading-panou` (copiat zilnic de sarcina agentului).
- `cloud/ceas/worker.js`: Cloudflare Worker `ceas-semnale` (cron din oră în oră, minutul 3) pornește workflow-ul în modul liniștit; secretul `GITHUB_TOKEN` stă doar în Cloudflare și expiră (de refăcut dacă mesajele întârzie din nou).
- `lab/agent.py`: al 5-lea jucător, agentul AI (din 2026-12-30: din 2027-01-02: o decizie pe zi, 10:37, pe graficul de 4 ore, cu știri; `agent/decizii.json` pe ramura `claude/focused-knuth-okrnpi`; workflow-ul de pe `main` o citește de acolo). Deciziile vechi nu se modifică niciodată.
- `lab/demo15.py`: robotul de 15 minute al utilizatorului, pornit 2026-12-29 pe bani de joacă (picat la test; pornit ca să vadă). Pe Telegram și în panou. Ceasul Cloudflare rulează din oră în oră pentru el.
- `lab/rapid.py`: robotul "Rapid" (15m, cumpără pe scădere), pe joacă din 2026-12-29; picat rău la test (2000 -> 208). Pe Telegram și în panou; aceeași logică în `app/panou.html`.
- `lab/binar.py` (opțiuni binare) și `lab/fx15.py` (Forex și Levier x10 pe 15m, din 2026-12-31): numai pe joacă, aceeași logică în panou, nu se trec pe bani reali. `python3 lab/fx15.py` completează `agent/fx15.json` (Kraken dă doar 7,5 zile; sarcina agentului îl rulează și îl copiază în `trading-panou`).
- `lab/turbo.py`: "Turbo" pe SOL-EUR (15m), pe joacă din 2026-12-31; picat rău la test (10.000 -> 1 cu taxe). În panou și (după main) pe Telegram.
- `lab/v27*.py`, `lab/v28*.py`, `lab/v26_audit.py`: Crypto Quant Lab (perpetuale, continuarea V2.6 din ChatGPT). Raport: `rapoarte/v27/RAPORT.md`. Date: `lab/v27_date.py` (4 min). V2.6 fragil, V2.7 picat, V2.8 RESPINS la confirmarea pe iul-dec 2026 (-13,7%). Perioada e consumată: idei noi se dovedesc numai pe date viitoare. V2.9 (`lab/v29.py`, criterii `rapoarte/criterii_v29.md`): candidat nedovedit, nepornit; V3.0 (`lab/v30.py`) RESPINSĂ, din ea rămâne V2.9b (treapta A, ordinele opuse anulate), nedovedită și nepornită; raport colorat: `lab/v29_raport.py`.
- Teste: `python3 -m unittest tests/test_risk.py`. Backtest: `lab/backtest.sh` (în cloud `CLOUD=1`, circa 6 min), apoi `lab/raport.sh`.

## Stare
Nicio strategie nu a trecut toate verificările; nicio strategie activă cu bani reali. Testat și respins și: Fibonacci, cele mai puternice monede, săptămânal cu sume mici, regula "Elan" din video, aur cu învățare, cele 3 tipare price action (detalii în JURNAL.md).
Din 2026-12-28 rulează pe joacă 4 roboți (Trend, Spargere, Elan, Forex) și agentul AI (o decizie pe zi, sarcina programată "Agentul AI: o decizie pe zi (conversație separată)", id `trig_01GDCTA7vr9nLZ7RzuNFZm9U`, legată de conversația `session_01FVxzNeMArt1aWKPx6F98m1`, până la 2027-03-28; ca să o muți în altă conversație: copiază-i textul într-una nouă legată de acea conversație și dezactiveaz-o pe cea veche). Urmărire înainte, fără schimbat regulile, circa 3 luni; scorul Forex e corect doar până spre sfârșitul lui martie 2027.
Testul final (EUR de la 2026-07-01) este neatins. Căutarea de reguli noi pe același trecut e oprită.
