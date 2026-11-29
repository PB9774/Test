# Backend workflow

Implement the synchronous POST operation in [openapi.json](../openapi.json). The handler owns validation, retrieval, orchestration, and report formatting. It can be developed with a fake summarizer that follows the [AI interface](ai.md).

1. Require JSON content type. Validate the parsed body against the request schema, including its raw length limit. Trim the topic and collapse whitespace for the response and downstream calls. Return 415 for unsupported content type or 400 for invalid JSON or schema violations.
2. Call `searchSources(topic)` to retrieve up to five ranked English Wikipedia introductions. Drop blank excerpts and duplicate article URLs. Assign one-based integer IDs after filtering and keep them stable through summarization and rendering.
3. If search succeeds with zero usable excerpts, return the empty 200 example with the normalized topic and matching Markdown heading. If retrieval fails, return a provider error instead.
4. Pass the topic and numbered excerpts to `summarizeFindings`. Validate its result as described in the AI workflow. If it returns no supported findings, use the same empty outcome.
5. For supported findings, return `completed` and only the cited sources, sorted by original ID, with excerpts omitted. Call `generateReport` on the same findings and source map to produce Markdown. Resolve IDs by lookup throughout so filtering out an uncited source cannot break links.
6. Catch failures and send the JSON error envelope from the contract. Map upstream timeouts to 504, provider failures or malformed model output to 502, local request throttling to 429, and unexpected application errors to 500. Keep provider credentials and raw provider errors server-side.

## Adapter for the earlier CLI design

The earlier `researchTopic` interface returned Markdown alone. Expose a structured orchestration result for HTTP and let the CLI print its `markdown` field. Map the earlier model finding field `sources` to the public `sourceIds` field once at the AI boundary. The response's top-level `sources` holds bibliographic records.

## Handoff check

Send the contract's example request against a handler with fake providers. Check success, no matches, malformed input, provider failure, and timeout. Include a finding that cites only source 3 and verify that both JSON and Markdown still link to source 3.
