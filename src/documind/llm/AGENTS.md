# llm/

The only package that talks to Anthropic. Everything else depends on the LLMClient
protocol in client.py, never on anthropic_client.py directly.

- LLMClient protocol: async methods, typed inputs and outputs (Pydantic). Tests use
  tests/fakes/FakeLLMClient implementing the same protocol.
- Retries: tenacity, 5 attempts, exponential backoff 1-30 s, only on 429, 529 and 5xx.
  Never retry 4xx validation errors.
- Every call sets an explicit timeout and a `purpose` (classify, extract, answer, agent).
- Every call writes one llm_calls row: purpose, model, tokens_in, tokens_out, cost_usd,
  latency_ms, ok. Prices per million tokens live in pricing.py.
- Structured output = tool use with the Pydantic schema as the tool input schema; the
  response is validated with the same model.
- Map SDK exceptions to LLMUnavailable (with ErrorCode) at this boundary. No SDK
  exception types leak to callers.
- Model names come from Settings (CLASSIFY_MODEL, EXTRACT_MODEL, ANSWER_MODEL).
