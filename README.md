# trading-lab

Sistem de trading crypto, **doar simulat** (`dry_run`). Stare și reguli: `CLAUDE.md`. Istoric: `JURNAL.md`. Plan și risc: `PLAN.md`.

## După o copiere nouă
1. `cp .env.example .env` și completează parola panoului (fișierul nu ajunge în git).
2. `lab/descarca.sh` descarcă prețurile (nu sunt în git), apoi `lab/verifica.sh`.
3. `docker compose up -d`, panoul: http://127.0.0.1:8080
