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
