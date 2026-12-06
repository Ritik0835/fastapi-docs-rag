# Baseline failure examples (dev set, child-section scoring)

## BM25 wins, dense misses

### syn-011: "How do I add the required OAuth2 scopes to the WWW-Authenticate header when raising an HTTPException in FastAPI?"

- Gold: `advanced/security/oauth2-scopes.md :: OAuth2 scopes > Use the scopes`
- BM25 top-1: the gold section. Dense top-1: `tutorial/security/first-steps.md`, a general security introduction.
- Why: the question uses exact terms ("scopes", "WWW-Authenticate", "HTTPException"), and those words appear in the target section. BM25 matches on them. Dense matches the broader topic, security, and ranks a general page higher.

### syn-089: "How can I install pytest with uv and run my FastAPI project's tests using a single command?"

- Gold: `tutorial/testing.md :: Testing > Run it`
- BM25 top-1: the gold section. Dense top-1: `Testing > Using TestClient`.
- Why: "pytest" and "uv" are exact tokens in the gold section, so BM25 matches them directly. Dense is pulled toward the more common testing topic, TestClient.

## Dense wins, BM25 misses

### hard-005: "How to implement Global Exception Handler"

- Gold: `tutorial/handling-errors.md :: Handling Errors > Install custom exception handlers`
- BM25 top-1: `how-to/custom-request-and-route.md :: ... > Accessing the request body in an exception handler`. Dense top-1: the gold section.
- Why: the question says "Global Exception Handler", but the docs say "custom exception handlers". BM25 matches the shared phrase "exception handler" in the wrong section. Dense matches the meaning: registering a handler for the whole app.

### hard-029: "How appropriate is it to store database client in lifespan (request) state?"

- Gold: `advanced/events.md :: Lifespan Events > Lifespan`
- BM25 top-5: no gold hit. Dense ranks the gold section 3rd, after `Use Case`, a sibling section about the same concept.
- Why: the question paraphrases "lifespan state", which the docs describe in the Lifespan section but without the same wording. BM25 finds only loosely related sections. Dense finds the concept, though it ranks a sibling above the gold section.
