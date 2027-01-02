# V3.4: V2.9b cu ordine răbdătoare; reguli stabilite ÎNAINTE de descărcarea datelor (2027-01-02)

Semnalele și mărimile sunt exact cele din V2.9b. Se schimbă doar execuția.
Acum: la piață, comision 0,05% + alunecare 0,02% (BTC/ETH) sau 0,05%.
Nou: la ora 12:00 UTC se pune ordin limită la prețul de atunci (maker 0,02%). Se socotește executat numai dacă prețul trece de limită cu 0,05%
(prudent, fiindcă nu știm coada). Dacă nu s-a executat în timpul de așteptare, se cumpără la piață la prețul de atunci, cu tot cu costul întreg;
mișcarea dintre timp se adaugă la cost.
Așteptare: 1, 3 sau 8 ore. Date: lumânări de 5 minute Binance, pentru ordinele reale V2.9b din 300 de zile trase la sorți (sămânța 34), 2021-2026.
Alegere pe jumătate din zile (prima jumătate din tragere), confirmare o singură dată pe cealaltă jumătate. Costul e mediu, ponderat cu mărimea ordinelor.
Trece dacă pe confirmare economia medie e peste 0,02% din rulaj ȘI limita de jos a intervalului de 90% (bootstrap pe zile) e peste zero.
Dacă trece: V2.9b și V3.3 se recalculează cu costul măsurat pe confirmare. Comisioanele Kraken 0,02%/0,05% sunt cele publicate pentru Europa.
