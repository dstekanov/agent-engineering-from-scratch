# EGO-008 · Restoring the UTC day

At the same instant, EGO could restore yesterday’s spend or omit today’s. A one-line startup change corrected all 24 mismatched binary readings and preserved the other 72. [Fork branch](https://github.com/dstekanov/ego/tree/fix/utc-budget-restoration) · [Reviewed diff](https://github.com/dstekanov/ego/compare/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1...472011fbd5b53d99b2072717b5e1276b96a02b8c)

**Conditional GO for upstream consideration.** The local correctness and regression criteria passed. Container and dependency CI remain unverified for the patch. Upstream submission and integration require separate authorization.

[Plan](PLAN.md) · [Measurements and review](RESULTS.md) · [Evidence and reproduction](ARTIFACTS.md) · [Original hypothesis](../../knowledge/decisions/008-ego-utc-midnight.md) · [Journal](../../sessions/2026-12-28.md)
