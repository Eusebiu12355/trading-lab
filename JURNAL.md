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
