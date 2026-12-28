# Aur + robot care învață: criterii scrise înainte (28.12.2026)

O singură rulare. Fără reglaje după rezultat.

- Date: XAUT-USDT (aur tokenizat) de pe OKX, 2023 până azi, 15m și 4h (4h din 15m).
- Principiu (A): cumpără când închiderea trece peste maximul ultimelor 20 de lumânări
  (rezistența). Iese la stop (risk.stop_distance) sau când închiderea cade sub
  minimul ultimelor 10 (suportul). Intrare la deschiderea următoare. O singură poziție.
- Învățare (B): aceleași semnale, plus o regresie ridge (lambda 10) refăcută lunar,
  doar pe semnale deja închise. Intrări: distanța de media 200, volatilitatea (ATR/preț),
  cât de tare e spargerea (în ATR), ora (sin, cos). Ia semnalul doar dacă prezice câștig.
  Începe după 100 de semnale închise.
- Mărime: risk.position_size. Cost 0,25% pe parte (arătăm separat și 0,10%).
- Comparație pe aceeași perioadă (de când B începe să decidă): A, B, cumpără-și-ține.
- B trece (la cost 0,25%) doar dacă TOATE: profit net > 0; factor de profit >= 1,15;
  scădere maximă <= 15%; >= 50 tranzacții; profit > 0 în ambele jumătăți; mai bine ca A.
