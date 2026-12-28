# Legacy Inventory

This file marks older components and their status.

| Path / Area | Status | Recommendation |
|---|---|---|
| `pyCruncher/Agent*.py` (OpenAI/Google/DeepSeek/Anthropic) | Legacy | Deprecated in place. Keep as reference only. |
| `pyCruncher/ToolScheme.py` | Legacy | Superseded by Hermes skills/tools. |
| `molecule_renderer/server.py` | Legacy / niche | Port useful pieces if needed; otherwise archive. |
| `prokop-bot/` | Legacy | Keep as archive of UI/chatbot experiments. |
| `tests/RAG_retrival_*` | Still useful | Good reference for lightweight local RAG; modernize separately if needed. |
| `doc/MCP_*` | Mixed | Still conceptually valid; tooling around MCP has matured since this was written. |
| `cpp/` and related analyzer code | Mixed | Some ideas still good; prefer current FireCore/SurfMol stack. |
| `Maxima/` and Maxima integration | Niche but useful | Keep/revive only if Maxima becomes part of active workflow again. |
| `doc/OpenCLBase.md`, `doc/NumIntegrationCL.md` | Still useful | Still relevant to pyOpenCL prototyping. |
| `docs/reorganization_plan.md` | Mixed | Useful for architectural thinking; many ideas are already implemented elsewhere. |
