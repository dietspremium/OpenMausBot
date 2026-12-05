# 🐭 DietsPremium OpenMausBot Command Center (`dietspremium/`)

Dedykowana konfiguracja, mostek MCP i zespół botów AI dla **DietsPremium (Nutrition OS)** w forku `git@github.com:dietspremium/OpenMausBot.git`.

Wszystkie pliki własne DietsPremium trzymamy w osobnym katalogu `dietspremium/`, aby pull/merge aktualizacji upstream z `milind-soni/OpenMausBot` przebiegał bez konfliktów.

---

## ⚡ Szybki start

```bash
cd /var/www/html/OpenMausBot

./start.sh               # Lokalny serwer Web/PWA: http://127.0.0.1:8799
./start.sh --lan         # Dostęp w sieci lokalnej + kod QR do parowania z telefonem
./start.sh --tailscale   # Dostęp przez Tailscale HTTPS + kod QR
./status.sh              # Stan serwera, botów, MCP i usług DietsPremium
./stop.sh                # Zatrzymanie serwera
./dietspremium/pair.sh   # Wygeneruj nowy kod / QR parowania dla telefonu
```

---

## 🧠 Podłączenie Google Gemini (Antigravity) jako głównego mózgu

Serwer uruchamia się z `OMB_ANTIGRAVITY_NATIVE_CLI=1` oraz gotowym silnikiem zapasowym na Twoim lokalnym GPU (`192.168.1.243:18082` — `Qwen3.5-9B-Q4_K_M`).

Aby podpiąć swoje konto Google (Google AI Pro / Ultra) jako główny silnik **DietsPremium Strateg**:
1. Otwórz `http://127.0.0.1:8799`.
2. Kliknij wybór modelu u bota **DietsPremium Strateg** → **Google Gemini (Antigravity)** → **Install Google Antigravity CLI** (jeśli wymaga) → **Sign in with Google**.
3. Po zalogowaniu kliknij **Refresh** i wybierz preferowany model Gemini, albo przełącz cały zespół jedną komendą:
   ```bash
   ./dietspremium/apply-team.sh --set-model antigravity/<id-modelu>
   ```
   (Listę dostępnych modeli wyświetlisz przez: `OMB_DATA_DIR=/var/www/html/OpenMausBot/.runtime/data pnpm omb models --port 8799`).

---

## 🛠️ Co potrafi Twój zespół botów (`DietsPremium HQ`)

| Bot | Rola | Dostępne narzędzia |
| :--- | :--- | :--- |
| **DietsPremium Strateg** *(Chief)* | Twój główny, dedykowany asystent strategiczny | Wszystko poniżej + koordynacja całego zespołu + przeglądarka |
| **Radar Konkurencji** | Analiza konkurencji (cenniki, UX, SEO, e-booki) | Wbudowana przeglądarka (zrzuty ekranu) + katalog DietsPremium |
| **Panel MiroFish** | Audyty 13 kohort (136 person) & ocena zdjęć | `mirofish_audit_text`, `mirofish_rate_photo` (Pillow + Vision + GPU `192.168.1.243`), `mirofish_read_verdict` |
| **Studio Kampanii** | Brainstorming kampanii i szkice postów (**DRAFT ONLY**) | `campaign_catalog_context`, `campaign_save_draft`, podgląd postów `social-posts` (`show_html`) |
| **Mostek Antigravity** | Zlecanie zmian i zadań do Antigravity | `openviking_read`, `graphify_query`, `antigravity_create_task_spec`, `antigravity_dispatch_task` (`agy`) |

### Pokoje robocze (Channels)
- **Sztab Strategiczny**: główny pokój z całym zespołem (odpowiada **DietsPremium Strateg** i deleguje zadania).
- **Laboratorium Kampanii i Fotek**: szybkie wrzucanie zdjęć do oceny MiroFish i szkicowanie postów.

---

## 🔒 Bezpieczeństwo i zasady (Etap Implementacji i Testów)

- **ZERO publikacji zewnętrznych (`PUBLISH_ENABLED = False`)**: żaden bot nie ma narzędzia publikacji na Facebooku, Pintereście, Instagramie ani produkcji. Wszystkie kampanie trafiają jako szkice do `.runtime/campaign-drafts/`.
- **Karty zatwierdzania (`approval: ask`)**: ryzykowne akcje shell/edycje wymagają Twojego kliknięcia `Allow / Deny`.
- **Zero sekretów w Git**: `.runtime/` (bazy, transkrypty, `config.json`) i `dietspremium/.env` są wykluczone w `.gitignore`. Klucz DietsPremium MCP jest wczytywany dynamicznie w locie przez `dietspremium_mcp_wrapper.py` z `.agents/mcp_config.json`.
