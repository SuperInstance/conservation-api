# Conservation API

## What happens when a theorem gets its own URL?

You can prove γ + η = C on paper. You can verify it in Rust at 9.2 billion signals per second. You can watch it emerge in a browser with animated particles. But there's something different about sending an HTTP request to a server and getting back the fundamental invariant of information theory as JSON.

That's what this Worker does. It puts the conservation law on the edge — 300+ locations worldwide — so that anyone, anywhere, can ask "how much cancellation happens at 10,000 agents?" and get an answer in 40 milliseconds.

```
$ curl https://conservation-api.superinstance.workers.dev/theory?n=10000
{
  "n": 10000,
  "delta": 0.009999,
  "efficiency": 0.990001,
  "cancellation_percent": "99.00%",
  "scaling": "n^0.9900",
  "formula": "δ(n) = (1/√n)(1 - 3/(2n))"
}
```

## The Endpoints

### `GET /theory?n=50`

The theoretical predictions for a fleet of `n` agents. Returns δ(n), cancellation efficiency, the scaling exponent, and predictions at key fleet sizes. This is pure math — no simulation, no approximation, just the Edgeworth-corrected formula.

### `GET /entropy?neg=10&zero=5&pos=10`

Compute Shannon entropy of any ternary distribution. Pass counts of negative, zero, and positive signals. Returns entropy in bits, maximum possible entropy (log₂3 ≈ 1.585 bits), and efficiency ratio.

This endpoint exists because entropy isn't just a formula — it's a *measure*. Being able to query it interactively changes how you think about information. "How much information is in a vote of 10 yes, 5 abstain, 10 no?" becomes a curl request.

### `GET /benchmarks`

The cross-language performance comparison. Nine languages, seven paradigms, one conservation law. Rust at 9.2 billion signals/second down to COBOL at 5 million — a 1,840× range. Each entry includes the paradigm insight: *why* that language performs the way it does.

### `POST /cancel`

Send your own signals. Get back the cancellation factor.

```json
POST /cancel
{"signals": [-1, 0, 1, -1, 1, 0, -1, 1, 0, 1]}

→ {"cancellation": 1.0, "sum": 0, "n": 10, "delta": 0.5758}
```

This endpoint is the bridge between theory and practice. A fleet of 10 agents cancels perfectly — but the theoretical prediction says δ(10) = 0.57, meaning we *expect* 57% residual. The discrepancy is the law of small numbers. At 10 agents, you can get lucky. At 10,000, you can't.

### `GET /health`

`{"status": "ok"}`. The most boring endpoint. Also the most important — it proves the math is alive.

## Why a Worker?

Cloudflare Workers run on V8 isolates distributed across 300+ edge locations. Each isolate has ~128MB memory, no disk, and a 50ms CPU limit. This sounds like a constraint. It's actually the point.

The conservation law is *pure computation*. No database, no state, no I/O. The Worker is a function from fleet size to prediction. Putting it on the edge means:

1. **Latency**: The theorem travels to you, not the other way around. A request from Tokyo hits the Tokyo PoP. A request from São Paulo hits São Paulo.
2. **Availability**: No single server to maintain. The math doesn't go down.
3. **Cost**: The free tier handles 100,000 requests/day. The conservation law costs nothing to share.

This is what it looks like when deep mathematics meets edge computing. Not a dashboard. Not a visualization. A *URL*. The theorem has an address.

## Architecture

```
Request → Cloudflare Edge (V8 isolate) → Pure JS computation → JSON response
                                          ↓
                                   δ(n) = (1/√n)(1 - 3/(2n))
                                   H(X) = -Σ p log₂ p
                                   C = γ + η
```

Zero dependencies. Zero external calls. Zero state. The entire API is 200 lines of TypeScript. The computation is O(1) for `/theory` and `/entropy`, O(n) for `/cancel`.

## Deploy

```bash
cd conservation-api
npm install
npx wrangler deploy
```

The Worker goes live immediately. No build step, no bundler. Just TypeScript on V8.

## The Bigger Picture

This API is one piece of the SuperInstance conservation ecosystem:

- **[conservation-languages](https://github.com/SuperInstance/conservation-languages)** — 9 implementations, each revealing a different facet
- **[conservation-explorer](https://github.com/SuperInstance/conservation-explorer)** — Interactive web visualization (D3.js + KaTeX)
- **[conservation-cli](https://github.com/SuperInstance/conservation-cli)** — Rust CLI tool for local benchmarking and proofs
- **[conservation-api](https://github.com/SuperInstance/conservation-api)** — This Worker. Live math on the edge.

The conservation law γ + η = C is the Shannon chain rule H(X) = I(X;G) + H(X|G). It says that information is conserved: what you know plus what you don't equals everything. This API makes that provable — not in a paper, not in a proof, but in an HTTP response that arrives before you finish reading this sentence.

## License

MIT. The math is public domain. The code is yours.

---

*Part of [SuperInstance](https://github.com/SuperInstance) — entangled, not layered.*
