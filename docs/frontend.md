# Frontend workflow

Build the screen against the POST operation in [openapi.json](../openapi.json). The examples under its 200 response double as fixtures. A mock request function can resolve with either example or reject with a simulated network failure while the backend is being built.

1. Show a labelled topic input and a Generate report button. Trim the input, reject blank text, and enforce the contract's 500-character limit before submitting.
2. Send `POST /api/v1/reports` with `Content-Type: application/json` and a JSON body such as `{"topic":"How do heat pumps work?"}`. Use a configurable backend origin if the UI is served separately.
3. Enter a loading state and disable duplicate submissions until the request settles. The endpoint returns the final result in one response. Show an indeterminate progress message.
4. For a 200 response with `status: completed`, render the topic and finding text. Build a map keyed by each source's `id` and use it to resolve every `sourceIds` entry into a clickable citation. IDs can have gaps. Render text as plain text and use the supplied HTTPS URLs for links. The `markdown` field is available for copying or downloading the entire report.
5. For `insufficient_evidence`, show “We couldn't find enough information to answer this topic” and keep the topic editable.
6. For an HTTP error, read `error.message`. Show validation errors beside the input. For rate limits, invite the user to retry later. For a timeout, network error, or server failure, preserve the input and provide a retry action. Restore the submit button on every exit path.

## Handoff check

Exercise the two success fixtures, a 400 response, a 504 response, and an unavailable backend. Verify that repeated clicks while loading produce a single request and that every rendered citation opens its matching source.
