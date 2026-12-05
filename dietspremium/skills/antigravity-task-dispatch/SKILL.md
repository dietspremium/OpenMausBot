---
name: antigravity-task-dispatch
description: "Inspect DietsPremium codebase via OpenViking and Graphify, author structured task specifications in .agents/specifications/, and dispatch tasks safely to Google Antigravity CLI (agy)."
---

# Przekazywanie Zadań i Zmian do Antigravity

Używaj tej procedury, gdy rozmowa prowadzi do konkretnej zmiany w kodzie, poprawki błędu, nowej funkcji albo audytu technicznego w `/home/code33/Projects/dietspremium/html`.

## Krok 1 — Zbierz kontekst (bez błądzenia po plikach)
1. Wywołaj `openviking_read` (`section="gotchas"` oraz odpowiedni `pod`, np. `shop_and_promotions.md` lub `opensearch_and_search.md`).
2. Wywołaj `graphify_query` (lub `mode="path"`) dla encji, kontrolera albo trasy, której dotyczy zadanie.

## Krok 2 — Zapisz czystą specyfikację zadania
1. Wywołaj `antigravity_create_task_spec`, podając:
   - zwięzły tytuł,
   - jasny cel biznesowy i techniczny,
   - wymagania (w tym 9 języków bez `|default`, WCAG AAA, testy `APP_ENV=test`, jeśli dotyczy),
   - listę dotkniętych plików/modułów z Graphify,
   - mierzalne kryteria akceptacji.

## Krok 3 — Uruchomienie w Antigravity CLI (`agy`)
- Dla **analizy / wyceny / planu bez modyfikacji plików**: wywołaj `antigravity_dispatch_task` z `mode="plan"`.
- Dla **faktycznej edycji kodu**: ZAWSZE najpierw pokaż użytkownikowi utworzoną specyfikację i zapytaj o zgodę na uruchomienie `antigravity_dispatch_task` w trybie `mode="accept-edits"` (lub pozwól mu otworzyć specyfikację bezpośrednio w Antigravity IDE).
- Po ważnych decyzjach zapisz krótkie podsumowanie przez `openviking_remember`.
