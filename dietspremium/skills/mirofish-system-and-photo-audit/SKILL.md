---
name: mirofish-system-and-photo-audit
description: "Run DietsPremium MiroLab 3-Layer Engine audits (25,000 personas 40% INT / 60% EXT via System 1 Laya + System 2 TinyTroupe Vision on local GPU 192.168.1.243:18082) on website pages, system features, copywriting, campaign posts, and multimodal photo ratings."
---

# MiroFish Offline — Audyt Systemu, Tekstów i Zdjęć (13 Kohort)

Używaj tej procedury zawsze, gdy użytkownik chce ocenić pomysł na funkcję, stronę, ofertę, tekst kampanii albo zdjęcie (hero, okładka diety/e-booka, produkt, karta social media).

## Dobór presetu kohort
- **`quick4`** (kohorty 1, 2, 7, 10) — szybki test podczas brainstormingu (~10–15 s).
- **`marketing`** (kohorty 1, 2, 3, 4, 5, 7, 8, 10) — pełny panel B2C + B2B + Gremium UX/CRO/SEO/WCAG dla postów, stron i kreacji.
- **`all12`** — dodaj Inwestorów (11) i Prawników UOKiK/BGB/RODO (12) dla stron sprzedażowych, regulaminów i cenników.
- **`all13`** — pełny panel wraz z Gremium Prawa Autorskiego & Antyplagiatu (13) dla e-booków, przepisów i zdjęć źródłowych.

## Audyt tekstu / funkcji / kampanii
1. Wywołaj `mirofish_audit_text` z treścią, typem (`context_type`) i dobranym presetem.
2. Zaprezentuj wynik w formie tabeli: `Kohorta | Wynik | Werdykt | Główne zastrzeżenie / Sugestia`.
3. Jeśli wynik < 90% lub któraś kohorta zgłosiła bloker, od razu zaproponuj poprawioną wersję i zapytaj, czy puścić re-audyt.

## Ocena zdjęć (Vision + Kohorty)
1. Gdy użytkownik wklei zdjęcie w czacie lub poda ścieżkę do pliku, najpierw sam dokładnie przyjrzyj się obrazowi (kompozycja, światło, artefakty AI, napisy, kolizje UI, emocje).
2. Wywołaj `mirofish_rate_photo` podając `image_path`, `context_type`, `preset` ORAZ swój obiektywny opis w `visual_description`.
3. Przedstaw:
   - obiektywną telemetrię Pillow (rozdzielczość, proporcje, dominujące kolory, kontrast WCAG AAA, ostrzeżenia EXIF/IPTC),
   - punktację każdej kohorty i średnią ważoną,
   - listę konkretnych poprawek do kadru lub gotowy ulepszony prompt do wygenerowania lepszej wersji.
