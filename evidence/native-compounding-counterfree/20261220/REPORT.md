# Counter-free K3 economics: independently qualified negative result (2026-12-20)

**Evidence qualification: PASS. Scientific strict two-corpus CPU-gain claim: REJECTED. Practical paired K3 gate: REJECTED.**

Native run 50567189940, job 156030633951, exact workflow checkout e3a4d65c50a6dbbd905cb04f45a843556e0a93b5. The independently frozen verifier is at b150cb45c658cfccc8b14d59ff0fe7674d8a3acf; its qualification JSON includes separate exact-order raw-log reconciliation. All 72 native receipts, full declaration summaries, stderr activation witnesses, process exit, timing and pinned CPU invocation matched the raw Actions log. 8,357,040 declaration checks with repetitions, zero reported typechecker errors; historical axiom policy (unsafe_permit_all_axioms) and one pretty-printer error per run unchanged. This is a receipt audit, not an independent second native execution or proof of kernel soundness.

## Results (median CPU seconds; six observations per arm per corpus)

| Corpus | Cold | K12 | K123 counter-free | Sham counter-free | Instrumented K123 | Instrumented sham |
|---|---:|---:|---:|---:|---:|---:|
| Std | 12.100 | 12.035 | 11.980 | 12.040 | 12.050 | 12.110 |
| Cedar | 38.690 | 38.220 | 37.675 | 37.535 | 37.660 | 38.195 |

Relative to cold: +0.992% Std, +2.623% Cedar. Relative to K12: +0.457%, +1.426%. Relative to matched counter-free sham: +0.498% Std, -0.373% Cedar. Positive means saved CPU. Median paired fractional savings versus sham were +0.497% (5/6 positive) and +0.273% (4/6 positive); these differ from the ratio of medians. Both are below the frozen 1% practical threshold. Primary condition required strictly better medians against all three comparators on both corpora; Cedar sham comparison fails. Median paired difference-in-differences for extra shared instrumentation was +0.005 s Std, -0.135 s Cedar. No consistent positive asymmetric overhead explaining the earlier negative K3 result is established.

Instrumented K3 reports 203,996,985 bypass events across the two corpora (84,407,278 Std and 119,589,707 Cedar) versus zero sham bypasses; opportunity counts vary slightly by observation. These diagnostic counts are not equivalent to costly reductions saved, and counter-free activity is supported by source relation, not direct counter measurements in timed free runs.

## The consequential distinction we missed

The exact immutable base source `src/eval.rs` SHA-256 1ac1a366e29087858d62765bb69f695b0bffea57fe7ef7d226aa3faa4ae5ca36 matches every native source manifest. [Its force_all at line 1248](https://github.com/metalogiclabs/mathgraph-lean-kernel/blob/08ddb26718c86213262943ca19ae8cf1b03fa922/src/eval.rs#L1248-L1252) already immediately returns for Value::Pi. K3's incremental semantic guard chooses exactly this input variant after the initial application. Thus the avoided function invocation already had an immediate no-reduction fast path. It does not avoid thunk forcing, unfolding, recursor reduction, store lookup or reduction bookkeeping on such calls. A compiler may inline the check; any residual net call/branch benefit is empirical, not implied by bypass count. This explains why a count of hundreds of millions of logical bypass events is not a warranted estimate of economic value. No claim about compiler inlining or cost attribution is established by the benchmark alone.

The remaining candidate is not more iterations of the same cheap-call bypass. It is a **cost-weighted consequential distinction**: find and justify the information that eliminates actually expensive work (not just calls already returning their argument), while accounting for the costs of discovering, representing, validating and reusing it. A small decisive next experiment is a native cost census by actual reduction class, followed by one matched guard targeting a nontrivial operation and its matched sham. This is a candidate design, not a performed experiment. Lifecycle costs remain unknown; the modest package-level gains versus cold cannot be causally assigned to K3 because sham also improves.

## Artifacts and lineage

- Evidence ZIP 17343625068: SHA-256 7038c6bfda1db1a88a6df78ea2819f6c94a3554ba5551ce94268052433591a5d
- Frozen Std ZIP 17342564554: SHA-256 b1a8547170402c26db47e2f05d077c04e4753e99830f0d56e8af20baf6b9c675; independently rehashed actual 551,674,936 corpus bytes: 0f7993829d6fcc8b07d177a3879024fbbc8908f7c6fd9cb2fa93370e4397e204.
- Frozen Cedar ZIP 17341391292 (prior native run; preserved in prior replay package): SHA-256 3404b366e90ed55688785f5b07737b034e98d7caa47e90fcb7abbeadadeacc9a; independently rehashed actual 829,313,017 corpus bytes: 3f019bea8c323ffac0f56c2de9fa53f814a6395f8c02b5fbfa2999db434bb98c.
- Prior warranted negative: 99e5260e4049c31fd41ad9e3b98c785a07139c06.
- Independently recalculated qualification: 432d6a370ee186003a6c82e60a848bc048d3761d.

No extra native job or production change was made. Bounded historical result only; no statistical claim of zero benefit, soundness theorem, prospective learning claim or leaderboard qualification.
