/**
 * conservation-api — Cloudflare Worker
 * 
 * Live API for the SuperInstance Conservation Law
 * 
 * Endpoints:
 *   GET  /                     — API info
 *   GET  /theory?n=50          — theoretical predictions for fleet size n
 *   GET  /entropy?neg=10&zero=5&pos=10 — Shannon entropy of a ternary distribution
 *   GET  /benchmarks           — cross-language performance comparison
 *   POST /cancel               — compute fleet cancellation for provided signals
 *   GET  /health               — health check
 */

export interface Env {
  // No bindings needed — all computation is pure
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    const path = url.pathname;
    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };

    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }

    try {
      switch (path) {
        case '/':
          return json(apiInfo(), corsHeaders);

        case '/theory': {
          const n = parseInt(url.searchParams.get('n') || '50');
          return json(theory(n), corsHeaders);
        }

        case '/entropy': {
          const neg = parseInt(url.searchParams.get('neg') || '0');
          const zero = parseInt(url.searchParams.get('zero') || '0');
          const pos = parseInt(url.searchParams.get('pos') || '0');
          return json(shannonEntropy(neg, zero, pos), corsHeaders);
        }

        case '/benchmarks':
          return json(benchmarks(), corsHeaders);

        case '/cancel': {
          if (request.method !== 'POST') {
            return json({ error: 'POST required' }, corsHeaders, 405);
          }
          const body = await request.json() as { signals: number[] };
          const signals = body.signals.map(s => Math.sign(s) as -1 | 0 | 1);
          return json(fleetCancellation(signals), corsHeaders);
        }

        case '/health':
          return json({ status: 'ok', timestamp: Date.now() }, corsHeaders);

        default:
          return json({ error: 'Not found', path }, corsHeaders, 404);
      }
    } catch (e) {
      return json({ error: String(e) }, corsHeaders, 500);
    }
  },
};

// ─── Core Math ─────────────────────────────────────────────────

/** δ(n) = (1/√n)(1 - 3/(2n)) */
function delta(n: number): number {
  if (n < 2) return 1.0;
  return (1.0 / Math.sqrt(n)) * (1.0 - 3.0 / (2.0 * n));
}

/** Conservation efficiency = 1 - δ(n) */
function efficiency(n: number): number {
  return 1.0 - delta(n);
}

/** Shannon entropy H(X) for ternary distribution */
function ternaryEntropy(neg: number, zero: number, pos: number): number {
  const n = neg + zero + pos;
  if (n === 0) return 0;
  let H = 0;
  for (const cnt of [neg, zero, pos]) {
    if (cnt > 0) {
      const p = cnt / n;
      H -= p * Math.log2(p);
    }
  }
  return H;
}

/** Fleet cancellation: 1 - |Σ signals| / n */
function fleetCancellation(signals: number[]): { cancellation: number; sum: number; n: number; delta: number } {
  const n = signals.length;
  if (n === 0) return { cancellation: 0, sum: 0, n: 0, delta: 1 };
  const sum = signals.reduce((a, b) => a + b, 0);
  return {
    cancellation: 1.0 - Math.abs(sum) / n,
    sum,
    n,
    delta: delta(n),
  };
}

// ─── Response Builders ────────────────────────────────────────

function apiInfo() {
  return {
    name: 'SuperInstance Conservation API',
    version: '1.0.0',
    description: 'γ + η = C — Shannon chain rule for fleet cancellation',
    endpoints: {
      'GET /theory?n=50': 'Theoretical predictions for fleet size n',
      'GET /entropy?neg=N&zero=N&pos=N': 'Shannon entropy of ternary distribution',
      'GET /benchmarks': 'Cross-language performance comparison',
      'POST /cancel': 'Compute fleet cancellation (body: {"signals": [-1,0,1,...]})',
      'GET /health': 'Health check',
    },
    formula: 'δ(n) = (1/√n)(1 - 3/(2n))',
    log2_3: Math.log2(3),
    repo: 'https://github.com/SuperInstance/conservation-languages',
  };
}

function theory(n: number) {
  const d = delta(n);
  const eff = 1 - d;
  return {
    n,
    delta: d,
    efficiency: eff,
    cancellation_percent: (eff * 100).toFixed(2) + '%',
    log2_3: Math.log2(3),
    formula: 'δ(n) = (1/√n)(1 - 3/(2n))',
    scaling: `n^${(1 - d).toFixed(4)}`,
    predictions: {
      '50_agents': { delta: delta(50), cancellation: efficiency(50) },
      '1k_agents': { delta: delta(1000), cancellation: efficiency(1000) },
      '1M_agents': { delta: delta(1000000), cancellation: efficiency(1000000) },
    },
  };
}

function shannonEntropy(neg: number, zero: number, pos: number) {
  const H = ternaryEntropy(neg, zero, pos);
  const n = neg + zero + pos;
  return {
    neg, zero, pos, total: n,
    entropy_bits: H,
    max_entropy_bits: Math.log2(3),
    efficiency: H / Math.log2(3),
    distribution: {
      p_neg: n > 0 ? neg / n : 0,
      p_zero: n > 0 ? zero / n : 0,
      p_pos: n > 0 ? pos / n : 0,
    },
  };
}

function benchmarks() {
  return {
    languages: [
      { name: 'Rust', paradigm: 'Systems (safe)', throughput_bps: 9.2e9, sig_per_s: '9.2B', key_advantage: 'rayon + LTO + unsafe pointers' },
      { name: 'Julia', paradigm: 'Scientific JIT', throughput_bps: 4.8e9, sig_per_s: '4.8B', key_advantage: 'JIT fusion, @fastmath' },
      { name: 'C', paradigm: 'Systems', throughput_bps: 3.2e9, sig_per_s: '3.2B', key_advantage: 'OpenMP, cache-aligned' },
      { name: 'Fortran', paradigm: 'Array HPC', throughput_bps: 1.0e8, sig_per_s: '100M', key_advantage: 'Array syntax, OpenMP' },
      { name: 'Octave', paradigm: 'Matrix', throughput_bps: 9.77e7, sig_per_s: '97.7M', key_advantage: 'Matrix-native, BLAS' },
      { name: 'D', paradigm: 'Systems (contracts)', throughput_bps: 5.0e7, sig_per_s: '50M', key_advantage: '@safe/@nogc, contracts' },
      { name: 'R', paradigm: 'Statistical', throughput_bps: 3.25e7, sig_per_s: '32.5M', key_advantage: 'Vectorized, distributions' },
      { name: 'Elixir', paradigm: 'Actor model', throughput_bps: 2.0e7, sig_per_s: '20M', key_advantage: 'GenServer, fault tolerance' },
      { name: 'COBOL', paradigm: 'Business', throughput_bps: 5.0e6, sig_per_s: '5M', key_advantage: 'Fixed-point, audit-grade' },
    ],
    fastest: 'Rust',
    slowest: 'COBOL',
    ratio_fastest_slowest: 1840,
    insight: 'System design (allocation, RNG, threading) accounts for ~10× variation. Language choice accounts for ~2×.',
  };
}

function json(data: any, headers: Record<string, string>, status = 200): Response {
  return new Response(JSON.stringify(data, null, 2), {
    status,
    headers: {
      'Content-Type': 'application/json',
      ...headers,
    },
  });
}
