# OpenMausBot agent notes

Before claiming a server or conversation change works, follow
[`docs/verification/README.md`](docs/verification/README.md). Always launch an
isolated fixture; never verify mutations against the user's live app or data.

UI changes follow [`DESIGN.md`](DESIGN.md).

## Comments

Write a comment only for what the code cannot say:

- a license or attribution notice;
- a fact forced by something outside this code (a vendor, CLI, OS, browser,
  Electron or protocol behaviour), with its version when it has one;
- the doc comment of a public contract: the wire types in `shared/`, the
  driver interface, the preload bridge, `config.json` fields people edit;
- a link to an upstream issue;
- a security invariant or a known open risk.

Do not narrate what the next line does, restate a name, record history ("used
to", "no longer", PR or issue numbers, plan or slice names: git has it), point
at other files, draw banners or leave commented-out code. When our own code
needs a paragraph to explain a surprise, change the code instead: a better
name, a type, an extracted function, one shared helper. A rule ("never X",
"must match Y") belongs in a type, a test or a lint rule. Never suppress a lint
rule that guards correctness; fix the code.

More specific `AGENTS.md` files override this note within their directories.

## 🏭 LOCAL-FIRST CODING RULE (STAŁA REGUŁA — priorytet nad domyślnym zachowaniem agenta)

Marker: LOCAL_FIRST_CODING_RULE_2026_12_12

1. **Kodowanie, testy, UX-audyt, copywriting i grafiki robi lokalny stack** (OpenCode → `http://127.0.0.1:18083/v1`: Qwen3-Coder-30B-A3B kod, medgemma-2-26B kohorta/vision, Z-Image-Turbo grafiki). Agent chmurowy (Antigravity/Claude/Gemini) NIE koduje domyślnie — jest orchestratorem: pisze brief, deleguje, recenzuje diff.
2. **Antigravity/chmura wchodzi dopiero**, gdy lokalny model nie radzi sobie (powtarzalne błędy, zadanie go przerasta) albo przy końcowej bramce jakości przed produkcją.
3. **Plan za duży dla Qwena (16 GB)?** Podziel na etapy, deleguj każdy etap lokalnie, sprawdź wykonanie każdego (testy/diff), potem sklej całość. Lokalny stack ma zawsze priorytet.
4. Jeśli lokalny serwer (:18083) nie odpowiada — zgłoś to użytkownikowi, zamiast po cichu kodować w chmurze.
