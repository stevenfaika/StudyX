# 17. Limitations and Future Work

## 17.1 Purpose

This chapter states the known limitations of the submitted system plainly, with
their practical impact and any available workaround. It then proposes future work
in priority order. The limitations are not hidden defects; each one is a
deliberate scope decision or an area that has not yet been verified, and each is
consistent with the final quality assurance report.

## 17.2 Known Limitations

| Area | Limitation | Impact | Workaround |
|---|---|---|---|
| Language model | The deterministic mock provider is the default; no real key is configured | No evidence of real-model answer quality | Configure an OpenAI-compatible provider and key for a real demonstration |
| Intent classification | Rule-based rather than model-based | Unusual phrasings may fall back to the general tutor path | Use clear, conventional wording; the fallback still answers |
| Harness evaluation | Checks structure, routing, persistence, and security only | Does not prove factual accuracy of generated content | Treat harness results as engineering evidence, not academic correctness |
| Web search | No search provider is configured | The web search tool reports unavailability | Set `WEB_SEARCH_PROVIDER=tavily` and supply a key |
| Document search | Metadata search over filename, course, and tags; no full-text endpoint | Content lookup on the documents page is limited | Ask the assistant a document question, which searches extracted chunks |
| Scanned documents | No OCR for image-only PDFs | Text cannot be extracted from scans | Detect and report the condition; use a text-based source |
| Semantic retrieval | Document chunks and memory use keyword overlap, not embeddings | Paraphrased material may be missed | Use keywords that appear in the source |
| Conversation | Individual chat turns are not persisted; no multi-turn context | Each request is independent | Save outputs as notes or memories for later reuse |
| Harness reads | Any authenticated student can read completed run results | Results are visible beyond administrators on a shared deployment | Execution remains administrator-only; restrict reads in a shared environment |
| Rate limiting | No login throttling or account lockout | Brute-force attempts are not slowed | Keep the demo local; add throttling before exposure |
| Security headers | No CSP, HSTS, or related headers | Browser-side hardening is reduced | Add headers at the reverse proxy |
| Transport | The application does not enforce HTTPS | Traffic is plaintext on the local machine | Terminate TLS at a reverse proxy |
| Configuration | The default `SECRET_KEY` must be replaced | A known key would undermine token security | Generate a random key before any real use |
| Development logging | `APP_ENV=development` echoes SQL and bound values | Local console shows query data | Set `APP_ENV=production` to disable echo |
| Responsive design | Verified through component tests and CSS review, not physical devices | Real-device layout issues may exist | Test on representative devices before a public demo |
| Bundle size | All routes are imported eagerly; the main bundle is about 845 kB | Slower first load on a slow network | Acceptable on localhost; add code splitting for production |
| Database | SQLite with a single writer | Concurrent users are not supported | Suitable for the single-user demonstration model |
| Theme | Only the light theme is available | No user preference for dark mode | None; the interface does not pretend otherwise |
| Task editing | Study tasks can be completed and deleted but not retitled | Minor inconvenience after generation | Delete and regenerate the plan when changes are large |
| Performance | Measurements come from one developer machine | Numbers are not service-level guarantees | Treat them as order-of-magnitude evidence |

## 17.3 Impact of the Limitations

The most significant limitation is the absence of a real language model. Every
skill, tool, memory path, and persistence layer is exercised end to end, and the
provider interface is designed so that a real model can be substituted through
configuration. What cannot be claimed without a key is the quality of generated
answers. The harness is honest about this: it verifies routing, execution,
persistence, and security, and it does not score factual correctness.

The second significant limitation is retrieval depth. Documents are chunked and
searched by keyword, and memory retrieval uses lexical overlap. This works for
demonstration material but will miss paraphrases and synonyms. The result shapes
are already compatible with an embedding-based implementation, so the change is
contained rather than structural.

The remaining limitations are deployment and verification concerns. They do not
affect the correctness of the demonstrated workflows, but they would need to be
addressed before the application was exposed to real users or used with
sensitive data.

## 17.4 Future Work

The following items are ordered by the value they would add to the project.

### Priority 1 — Core AI and security maturity

1. **Integrate and evaluate a real language model.** Configure the
   OpenAI-compatible provider, add a human or model-judged evaluation set, and
   compare answer quality against the mock baseline. This is the largest gap in
   the current evidence.
2. **Add embedding-based retrieval.** Replace keyword scoring in document search
   and memory retrieval with vector similarity so that paraphrased material is
   found. The existing relevance policy is the intended substitution point.
3. **Add an OCR pipeline for scanned PDFs.** Detect image-only pages and run
   optical character recognition so that scanned lecture material becomes
   usable.
4. **Persist conversations and support multi-turn context.** Store dialogue
   turns and pass a bounded history to the orchestrator so that follow-up
   questions such as "explain that again more simply" work naturally.
5. **Add rate limiting and account lockout.** Protect the login endpoint and
   cost-bearing agent endpoints before any public deployment.
6. **Add security headers.** Introduce Content-Security-Policy,
   `X-Content-Type-Options`, `Referrer-Policy`, and HSTS at the application or
   reverse proxy.
7. **Restrict harness reads to administrators.** Execution is already
   administrator-only; aligning read access removes the remaining exposure on a
   shared deployment.

### Priority 2 — Usability and delivery

8. **Introduce route-level code splitting.** Lazy-load pages and the charting
   library to reduce the initial bundle below the current 845 kB.
9. **Test on physical mobile and tablet devices.** Confirm the drawer,
   touch targets, and chart layouts on representative hardware.
10. **Add a backend dashboard aggregate endpoint.** Replace the eight parallel
    client requests with a single composed response.
11. **Add full-text document search.** Use SQLite full-text indexing or the same
    chunk index used by the assistant, so the documents page can search content.
12. **Support task title and duration editing.** Complete the planner's edit
    surface so that generated tasks can be adjusted without regeneration.
13. **Persist theme preference and add a dark theme.** Replace the current
    light-only interface with a stored user preference.

### Priority 3 — Engineering and operations

14. **Migrate to a server database for concurrent use.** Move from SQLite to a
    production database if the application is to serve multiple users.
15. **Add continuous integration.** Run the backend suite, frontend suite,
    build, and harness on every change, with published artefacts.
16. **Add dependency and container scanning.** Include vulnerability checks in
    the delivery pipeline.
17. **Perform a formal accessibility audit.** Extend the current review with
    automated and manual checks against a recognised standard.

## 17.5 Summary

The submitted system is complete for its intended purpose: a single-user,
locally hosted study partner that demonstrates a full-stack application, a
pluggable agent architecture, a persistent memory system, and a rigorous
evaluation harness. The limitations above define the boundary between what has
been proven and what remains future work. None of them contradicts a verified
result, and each has a clear, bounded path forward.
