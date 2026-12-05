---
name: competitor-analysis
description: "Structured competitor & market intelligence protocol for DietsPremium using OpenMausBot's built-in browser: hero positioning, pricing/paywall tears, UX/CRO gaps, SEO/GEO signals, and actionable counter-plays."
---

# Analiza Konkurencji (DietsPremium Market Intelligence)

Używaj tej procedury, gdy użytkownik prosi o zbadanie konkurenta (aplikacje dietetyczne, portale z przepisami, platformy B2B dla dietetyków/trenerów, sklepy wellness, wydawcy e-booków Amazon KDP/Empik/Publio).

## Procedura krok po kroku
1. **Otwórz strony konkurenta w wbudowanej przeglądarce** (strona główna, cennik/subskrypcje, przykładowa dieta/przepis/produkt, landing B2B). Zrób zrzuty ekranu kluczowych sekcji i zapisz je w katalogu roboczym.
2. **Sprawdź kontekst DietsPremium**: wywołaj `dietspremium_system_snapshot` lub `campaign_catalog_context`, aby porównać ich ofertę z realnym stanem DietsPremium.
3. **Wypełnij 5-punktowy raport**:
   - **Obietnica w 5 sekund (Hero & Value Prop)**: co mówią nad linią zgięcia, jakie emocje budzą.
   - **Cennik, Trial i Monetyzacja**: ceny, okresy próbne, upselle, brakujące lub ukryte koszty.
   - **UX / Funkcje / Przewagi techniczne**: kalkulatory, generatory, aplikacja mobilna, AI/MCP.
   - **Luki i słabe punkty konkurenta**: gdzie DietsPremium jest już mocniejsze (np. miary domowe bez wagi, 178 diet, grupy krwi ABO, Stack Auditor leków, Vision AI, 0 zł trial, MCP dla Claude/ChatGPT/Gemini, 9 języków).
   - **3 konkretne akcje dla nas**: (a) zmiana produktowa/UX (do przekazania przez `antigravity_create_task_spec`), (b) kontrkampania postowa (do `Studio Kampanii` w trybie DRAFT ONLY), (c) test hipotezy w `mirofish_audit_text`.
4. **Higiena bezpieczeństwa**: nigdy nie zakładaj kont na prawdziwe dane, nie dokonuj płatności, niczego nie publikuj.
