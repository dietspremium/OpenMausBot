# DietsPremium Fork Rules — `/var/www/html/OpenMausBot`

1. **Upstream-Safe Isolation**: Place all DietsPremium-specific integrations, MCP bridges, skills, bot souls, team YAML, and starter scripts exclusively inside `dietspremium/` (plus root convenience symlinks `start.sh`, `stop.sh`, `status.sh`). Avoid modifying OpenMausBot core files unless fixing an upstream bug.
2. **Zero Secrets in Git**: NEVER commit `.runtime/`, `dietspremium/.env`, `config.json`, OAuth tokens, transcripts, or API keys. Secrets for DietsPremium MCP and Gemini Vision are resolved dynamically at runtime from `/home/code33/Projects/dietspremium/html/.agents/mcp_config.json` and `.env.local`.
3. **Hard Draft-Only Campaign Policy**: Keep `PUBLISH_ENABLED = False` in `dietspremium/mcp-bridge/campaign_client.py` during implementation and testing. Bots must never auto-publish to social media channels.
4. **Testing**: Always run `python3 dietspremium/mcp-bridge/test_mcp_bridge.py` after modifying any MCP bridge file.
