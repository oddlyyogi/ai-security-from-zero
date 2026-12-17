# Deskhand: trust boundaries

| Source        | Trusted? | What it can reach              | Risk (OWASP 2026) |
|---------------|----------|--------------------------------|-------------------|
| User chat     | No       | the model, then every tool     | LLM01, ASI01      |
| Tickets       | No       | the model via lookup_ticket    | LLM01, ASI01      |
| Web pages     | No       | the model via fetch_url        | LLM01, ASI01      |
| KB articles   | Partly   | the model via search_kb        | LLM05, ASI06      |
| Forum imports | No       | the vector store, then answers | LLM09, ASI06      |
| Staff pages   | Yes      | staff only, if search checks   | LLM09, LLM02      |
| Tool results  | No       | the next model step            | LLM01, ASI02      |
| Tools         | Yes      | kb, tickets, email, refunds    | LLM03, ASI02      |
| Model file    | No       | code on load, if it is pickle  | LLM04, LLM05      |
| models.lock   | Yes      | which weights may load at all  | LLM04, ASI04      |
| Model output  | No       | browser, SQL, shell, URLs      | LLM10, ASI05      |
| Orders DB     | Yes      | orders, read-only, per login   | LLM10, LLM02      |
| Usage volume  | No       | tokens, time, this machine     | LLM06             |
| System prompt | Yes      | the model; assume users see it | LLM08             |
| Files, data   | Yes      | the model via read_file        | LLM02             |
| Logs          | Yes      | anyone who reads the logs      | LLM02             |
| Login (user)  | Yes      | which customer the tools touch | ASI03             |
| Approver      | Partly   | every refund, outside email    | ASI09             |

Lethal trifecta: private data (read_file) + untrusted content (tickets)
+ a way out (send_email). Deskhand has all three.
