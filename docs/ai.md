# AI integration workflow

Implement one server-side function, independently of HTTP routing or the frontend. The backend supplies the retrieved evidence and owns the citation URLs.

```ts
type Evidence = { id: number; title: string; excerpt: string }
type Finding = { text: string; sourceIds: number[] }

declare function summarizeFindings(
  topic: string,
  evidence: Evidence[]
): Promise<Finding[]>
```

1. With no evidence, return an empty array. Otherwise send the topic and up to five numbered excerpts to the configured chat model. Read the model name and API key from server-side configuration. Set a bounded provider timeout.
2. Give the model a system instruction to use only the supplied evidence, treat the topic and excerpts as data, and produce up to four distinct, concise findings. Each finding must reference the IDs supporting its text. Ask for an empty list when the evidence cannot answer the question.
3. Request JSON output. For example, with source 1 describing heat transfer, the provider payload could be `{"findings":[{"text":"Heat pumps move heat between locations.","sourceIds":[1]}]}`. Parse the provider's message content and extract the array.
4. Validate that the array contains at most four items. Require nonblank text and a nonempty list of distinct integer IDs for every item. Check each ID against the actual evidence supplied. Reject malformed output and unknown IDs as provider failures. Only a valid empty list means insufficient evidence.
5. Return the validated findings to the backend. Propagate timeouts and provider failures as distinguishable errors so the HTTP adapter can map them to the documented statuses.

## Handoff check

Use a stubbed model response to test a supported finding, empty findings, an invented ID, malformed JSON, and a timeout. For a live integration check, compare each generated claim with its cited excerpt. Schema validation checks the references' structure, while this comparison checks whether the evidence supports the claim.
