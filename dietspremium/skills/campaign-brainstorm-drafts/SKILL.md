---
name: campaign-brainstorm-drafts
description: "Brainstorm and draft DietsPremium ad & social media campaigns based on live platform services, preview posts in chat with show_html, audit with MiroFish, and store strictly as local drafts (PUBLISH HARD-DISABLED)."
---

# Brainstorming Kampanii i Szkice Postów (TWARDE DRAFT-ONLY)

**ZASADA ZERO-PUBLIKACJI**: Podczas implementacji i testów **NIGDY nie publikujesz postów** na Facebooku, Pintereście, Instagramie, LinkedIn ani żadnych zewnętrznych kanałach. Każda kampania kończy się lokalnym szkicem (`campaign_save_draft`) oraz wizualnym podglądem w czacie.

## Przepływ pracy
1. **Zbierz aktualne usługi i zasady marki**:
   - Wywołaj `campaign_catalog_context` (filary Free / PRO / Trener / Studio / E-booki / Sklep, paleta `#FFFFFF / #F5F5F4 / #1AD5B0 / #141414`, 60 zatwierdzonych szablonów 1080×1080, 4 strony FB + 4 tablice Pinterest, zero X).
   - Jeśli potrzebujesz realnych danych (np. konkretny przepis, dieta, e-book, produkt w sklepie), wyszukaj je przez serwer MCP `dietspremium`.
2. **Zaproponuj 3–5 kątów kreatywnych** dopasowanych do konkretnych kohort (np. Redukcja bez wagi, IO/Niski IG, Programista na Pompie IT, Dietetyk/Trener B2B, Strefa Kobiet).
3. **Stwórz szkice postów + podgląd na żywo**:
   - Przypisz każdemu postowi konkretny layout z 60 wariantów (`recipe V1..V20`, `diet_template V1..V10`, `article V1..V10`, `subscription V1..V10`, `thematic V1..V10`).
   - Użyj wbudowanego skilla `social-posts` (`show_html`), aby od razu wyrenderować interaktywny podgląd postu/karuzeli w oknie czatu.
4. **Przepuść polską wersję przez MiroFish**:
   - Wywołaj `mirofish_audit_text` (`context_type="campaign_post"`, `preset="marketing"`). Popraw copy, jeśli średnia < 90% lub wykryto AI slop / błędy kliniczne.
5. **Zapisz jako lokalny szkic**:
   - Wywołaj `campaign_save_draft`, podając nazwę kampanii, cel, kohorty docelowe i listę postów. Zwróć ścieżkę do zapisanego szkicu JSON/Markdown.
