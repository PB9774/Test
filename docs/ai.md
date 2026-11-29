# AI integration workflow

Implement one server-side function, independently of HTTP routing or the frontend. The backend supplies the retrieved evidence and owns the citation URLs.

The summarizer uses Python 3.10+ and the standard library. From the project root, import the function and pass the numbered excerpts.

```python
from src.summarize import summarize_findings

evidence = [{"id": 3, "title": "Heat pump", "excerpt": "Heat pumps transfer heat."}]
findings = summarize_findings("What do heat pumps do?", evidence)
```

1. With no evidence, return an empty array. Otherwise send the topic and up to five numbered excerpts to the configured LM Studio chat model. Network operations use a 60-second socket timeout.
2. Give the model a system instruction to use only the supplied evidence, treat the topic and excerpts as data, and produce up to four distinct, concise findings. Each finding must reference the IDs supporting its text. Ask for an empty list when the evidence cannot answer the question.
3. Request JSON output. For example, with source 1 describing heat transfer, the provider payload could be `{"findings":[{"text":"Heat pumps move heat between locations.","sourceIds":[1]}]}`. Parse the provider's message content and extract the array.
4. Validate that the array contains at most four items. Require nonblank text and a nonempty list of distinct integer IDs for every item. Check each ID against the actual evidence supplied. Reject malformed output and unknown IDs as provider failures. Only a valid empty list means insufficient evidence.
5. Return the validated findings to the backend. Propagate timeouts and provider failures as distinguishable errors so the HTTP adapter can map them to the documented statuses.

## Local setup

Load a chat model that supports structured output and start the server in LM Studio's Developer tab. Copy the model identifier shown there. In the PowerShell session that will run the backend, set the following variable with that identifier. [LM Studio structured output guide](https://lmstudio.ai/docs/developer/openai-compat/structured-output)

```powershell
$env:LM_STUDIO_MODEL = "your-model-identifier"
```

The default base URL is `http://127.0.0.1:1234/v1`. Set `LM_STUDIO_BASE_URL` if your server uses a different address, including the `/v1` suffix. If you enabled authentication in LM Studio, set `LM_STUDIO_API_TOKEN` in the backend environment. [LM Studio authentication](https://lmstudio.ai/docs/developer/core/authentication)

After setting the model identifier, run the Python example above from the project root to check live inference.

## Handoff check

The function returns a list of dictionaries with `text` and `sourceIds`. It performs blocking I/O. From an asynchronous Python handler, use `await asyncio.to_thread(summarize_findings, topic, evidence)`. Catch `SummarizationError` and map its `code` to the contract's HTTP status. Use 504 for `upstream_timeout`, 502 for `upstream_error`, and 500 for `internal_error` (missing model configuration).

Run the offline checks with `python -m unittest discover -s test -v`.

Use a stubbed model response to test a supported finding, empty findings, an invented ID, malformed JSON, and a timeout. For a live integration check, compare each generated claim with its cited excerpt. Schema validation checks the references' structure, while this comparison checks whether the evidence supports the claim.
