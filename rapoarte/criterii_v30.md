# V3.0: reguli stabilite ÎNAINTE de rulare (2027-01-02)

Semnalele rămân cele din V2.9 (T+X+F, numai cripto). Se schimbă doar construcția contului, ca să scadă taxele și scăderea.
Toți anii au fost deja văzuți, deci nimic de aici nu e dovadă.

Trepte, fiecare o include pe cea dinainte, parametrii fixați acum și necăutați:
- A: o singură carte: pozițiile opuse pe aceeași monedă se anulează, plătești taxe doar pe diferență.
- B: bandă: o monedă se ajustează numai dacă ținta diferă de poziție cu peste 1% din cont (sau ținta e zero).
- C: în X și F, mărimea e invers proporțională cu volatilitatea pe 30 de zile, în loc de egală.
- D: volatilitatea întregii cărți (60 de zile) e ținută la cel mult 20% pe an; numai micșorează.
Fără levier. Costuri, finanțare și reinvestire ca înainte.

Alegere: cel mai mare Sharpe pe 2021-2024 dintre V2.9, A, AB, ABC, ABCD. 2025-2026 se afișează separat, după alegere.
V3.0 e mai bună decât V2.9 numai dacă are Sharpe mai mare ȘI scădere mai mică și pe 2025-2026. Altfel se respinge.

Levier (1,5 / 2 / 3), doar informativ: cel mai rău moment al zilei se calculează cu toate monedele la extremul potrivnic deodată
(prudent); dacă averea scade sub 5% din poziții, contul se consideră lichidat.
