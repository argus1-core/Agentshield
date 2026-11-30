# Caching

## Exact prompt cache (on by default)

Identical requests (same model, messages, temperature — whitespace-normalised) are answered from SQLite in about a millisecond at $0. Responses containing tool calls are not cached. Header `X-AgentShield-Cache: HIT | MISS | BYPASS` (streams bypass the cache). Default TTL 24 h. Toggle under **Governance → Prompt cache**; purge with **Purge prompt cache**.

## Semantic cache (opt-in)

Answers *rephrased* questions from cache: "How do I reset my password?" ≈ "How can I reset my password please?".

Safety rules, because a wrong answer is worse than a cache miss:

- Only the **last user message** is compared. Model, system prompt and all earlier messages must be identical (context hash).
- Requests offering **tools** are never served semantically.
- The **entity guard** requires numbers, identifiers, quoted strings and names to match exactly — "capital of France" never answers "capital of Spain", "deploy 2.3" never answers "deploy 2.4".

Header `X-AgentShield-Cache: SEMANTIC` and `X-AgentShield-Similarity: 0.87`; the JSON body gets `_semantic: {similarity, matched}`.

### Embedders

| Embedder | Install | Catches |
| :--- | :--- | :--- |
| Hashed character n-grams (default, threshold 0.80) | built in | rephrasings, word order, typos, punctuation |
| FastEmbed `paraphrase-multilingual-MiniLM-L12-v2` (threshold 0.90) | `pip install "agentshield-gateway[semantic]"` | true paraphrases in 50+ languages |

The first FastEmbed use downloads the model (~120 MB). Force the built-in embedder with `AGENTSHIELD_SEMANTIC_EMBEDDER=hashing`. Override the threshold in `settings.json → semantic_cache.threshold`.
