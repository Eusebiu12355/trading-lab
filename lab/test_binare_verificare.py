#!/usr/bin/env python3
"""Verificarea regulii RSI 30/70 pe luni noi, fără și cu 1 minut întârziere. Criteriu: JURNAL.md."""
from test_binare import fetch, rules

NAME = "RSI 30/70"


def rate(c, delay):
    sig, win, total = rules(c), 0, 0
    for i in range(50, len(c) - 2 - delay, 2):
        s, move = sig[i][NAME], c[i + 2 + delay] - c[i + delay]
        if s and move:
            total += 1
            win += (move > 0) == (s > 0)
    return f"{win / total:.2%} din {total}"


if __name__ == "__main__":
    for label, a, b in (("sep 2025", "2025-09-01", "2025-10-01"), ("oct 2025", "2025-10-01", "2025-11-01"),
                        ("nov 2025", "2025-11-01", "2025-12-01"), ("dec 2025", "2025-12-01", "2026-01-01")):
        c = fetch(a, b)
        print(f"{label}: pe loc {rate(c, 0)} | după 1 minut {rate(c, 1)}")
