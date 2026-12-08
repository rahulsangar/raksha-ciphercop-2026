# SARA: offline mode (design stage, not built)

A design for running a RAKSHA-style response when there is no internet. **This is an architecture design only. It is not part of the working prototype in this repository.**

## Components (on one coordinator laptop)
- **FastAPI backend:** REST endpoints, WebSocket server for real-time updates, authentication and authorization, case management, dispatch management, analytics and reporting.
- **AI engine:** Gemma 4 E4B served locally through Ollama (`gemma4:e4b`). One multimodal model that accepts text, image and audio. Output: priority level (P1 to P5), situation summary, resource recommendation, response instructions.
- **Agent and tools layer:** coordinator agent with tool (function) calling: resource manager, ETA estimator, notification manager.
- **Data layer:** SQLite (cases, users, resources, dispatch logs).
- **Offline knowledge base (RAG):** retrieval-augmented generation over local documents (WHO guidelines, NDMA protocols, first-aid manuals, flood response SOPs, medical guidelines).

## Flow
1. Victim submits text, photo or voice from a phone browser (no app).
2. AI processes the report offline.
3. Priority and recommendation are produced.
4. Coordinator dispatches teams or boats.
5. Victim receives status and ETA.

## Open questions
- How phones reach the laptop is not specified in this design.
- Reach is limited to people who can connect to the coordinator laptop.
