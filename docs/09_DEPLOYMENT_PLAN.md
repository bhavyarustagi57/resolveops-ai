# Deployment feasibility

## Selected path

Use one Docker-built Render web service, serving compiled React assets and FastAPI under one HTTPS origin, with same-region Render PostgreSQL. Build in stages, bind at the host-provided port, and deliver one image containing the Python app and MCP subprocess. Run migrations before traffic is accepted under a single-writer deployment policy. Store business state in PostgreSQL, and treat container files as temporary.

| Option | Cost and behavior | Decision |
| --- | --- | --- |
| Render free service and free Postgres | Zero base compute cost subject to allowances. Web service sleeps after 15 idle minutes and may take about a minute to wake. Free database expires 30 days after creation. | Start here if budget is zero and cold-start/retention checks meet demo needs. |
| Render paid web plus managed database | Always-on web instances start at USD 7/month, with database, storage/taxes and model usage separate. Confirm exact database and full cost in checkout. | Prefer for evaluator availability if the candidate approves spend. |
| Railway with PostgreSQL | Hobby starts at USD 5/month, applied toward usage. Actual service and database cost depends on usage. Confirm storage and sleep behavior for the selected plan. | Contingency if Render access or deployment fails. |
| Split static site and API | Separate billing or scaling can help later. Cookies, cross-origin streaming and environment values add setup and debugging. | Keep one public origin for the MVP. |

## Model access and early feasibility

- Primary candidate is a tool-capable Gemini Flash option available in the candidate's Google AI Studio account. Free-tier access and quotas vary. Use synthetic records and record the tested model ID under LLM_MODEL. The fallback is a tool-capable OpenAI API model via its own adapter, account, key and billing. Application API access is separate from the user's ChatGPT or Codex access.
- Before or at the start of Prompt 2, the candidate can confirm access to Google AI Studio or OpenAI and add a server-side key to a local ignored environment file. Also confirm GitHub and Render account access and preferred spend. Never paste credentials in chat or source. The operator supplies the key so evaluators can use the app without one.
- As soon as credentials and a runnable environment are available, execute a minimal real model request with one native tool and a bounded structured final response. Capture successful schema validation, tool result round trip, provider usage fields and latency without retaining secrets. Repeat on the fallback if configured. Confirm rate limits, estimated cost at public demo caps, and provider-account spend settings.
- Start Docker Desktop and use docker info to confirm the engine. Then prove local PostgreSQL connectivity, migration and restart persistence. If local Docker is blocked, use an explicitly authorized existing isolated PostgreSQL endpoint or resolve native/container access before database acceptance.
- Verify free/paid hosting eligibility and PostgreSQL persistence early. When deployment is authorized, check first load from an incognito window, live event timing and reconnect without buffering, one real tool-using run and a persistent approval. Confirm startup recovery, allowed origin, health/readiness endpoints, capped concurrent runs, abuse limits and expired-session cleanup.
- Public release requires approval to publish code and deployment and separate permission for paid resources. Provisioning a live URL and smoke testing are Phase 6 deliverables. Record URL only after deployment and plan for free database expiry or an approved upgrade through evaluation.

- [Render free limits](https://render.com/docs/free)
- [Render Docker hosting](https://render.com/hosting/docker)
- [Render pricing](https://render.com/pricing)
- [Railway pricing](https://docs.railway.com/pricing/plans)
- [Gemini tool calling](https://ai.google.dev/gemini-api/docs/function-calling)
- [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing)
- [OpenAI tool calling](https://platform.openai.com/docs/guides/function-calling)
- [OpenAI API pricing](https://platform.openai.com/pricing/)
- [Separate ChatGPT and API billing](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)
