---
name: dietspremium-system-context
description: "Fast, low-token orientation across DietsPremium (Nutrition OS) using OpenViking memory, Graphify AST graph, system health snapshot, and live DietsPremium MCP v2."
---

# Kontekst Systemowy DietsPremium (Nutrition OS)

Zanim przeanalizujesz problem, zasugerujesz zmianę w aplikacji albo odpowiesz na pytanie o możliwości platformy:

1. **Pamięć projektowa (OpenViking)**: wywołaj `openviking_read(section="overview")`, a następnie przeczytaj właściwy `pod` (np. `shop_and_promotions.md`, `ai_and_mirofish.md`, `opensearch_and_search.md`, `security_and_secrets.md`).
2. **Architektura kodu (Graphify)**: zamiast ręcznie przeglądać foldery, użyj `graphify_query` lub `graphify_query(mode="path", ...)`.
3. **Żywy stan usług**: wywołaj `dietspremium_system_snapshot`, aby potwierdzić dostępność `dietspremium.dev.com`, OpenViking `:1933` i węzła GPU `192.168.1.243:18082`.
4. **Dane encji na żywo**: korzystaj z narzędzi serwera MCP `dietspremium` (`/_mcp/search/*` i `/_mcp/management/*`) dla rzeczywistych przepisów, diet, planów treningowych, e-booków i produktów.
