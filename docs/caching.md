# Caching

## Exact prompt cache (on by default)

Identical requests (same model, messages, temperature — whitespace-normalised) are answered from the local SQLite cache at $0 — about 2 ms end to end through the gateway in our benchmark (`python scripts/benchmark.py`), versus hundreds of milliseconds for a provider call. Responses containing tool calls are not cached. Header `X-Custos-Cache: HIT | MISS | BYPASS` (streams bypass the cache). Default TTL 24 h. Toggle under **Governance → Prompt cache**; purge with **Purge prompt cache**.

## Semantic cache (opt-in)

Answers *rephrased* questions from cache: "How do I reset my password?" ≈ "How can I reset my password please?".

Safety rules, because a wrong answer is worse than a cache miss:

- Only the **last user message** is compared. Model, system prompt and all earlier messages must be identical (context hash).
- Requests offering **tools** are never served semantically.
- The **entity guard** requires numbers, identifiers, quoted strings and names to match exactly — "capital of France" never answers "capital of Spain", "deploy 2.3" never answers "deploy 2.4".

Header `X-Custos-Cache: SEMANTIC` and `X-Custos-Similarity: 0.87`; the JSON body gets `_semantic: {similarity, matched}`.

### Embedders

| Embedder | Install | Catches |
| :--- | :--- | :--- |
| Hashed character n-grams (default, threshold 0.80) | built in | rephrasings, word order, typos, punctuation |
| FastEmbed `paraphrase-multilingual-MiniLM-L12-v2` (threshold 0.90) | `pip install "custos-ai[semantic]"` | true paraphrases in 50+ languages |

The first FastEmbed use downloads the model (~120 MB). Force the built-in embedder with `CUSTOS_SEMANTIC_EMBEDDER=hashing`. Override the threshold in `settings.json → semantic_cache.threshold`.
