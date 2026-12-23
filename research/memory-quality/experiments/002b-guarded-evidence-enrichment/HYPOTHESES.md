# Predictions

- H1 (exploratory) A and B accept both stale replacements and undo corrected text. D rejects stale writes.
- H2 (safety) C has at most one mutating winner per observed revision. Every acknowledged new ref survives other guarded additions to an unchanged target. Stale snapshots cannot restore text, edit history or cross deletion.
- H3 (safety) Unsupported targets are omitted from persisted fetch. Protected writes fail without mutation or disclosure. A positive response requires authoritative confirmation. Restart preserves a committed write.
- H4 (compatibility) Ordinary clients retain the 002 semantics. Only the optional fetch parameter, new tool and conditional response field are additive.
- H5 (exploratory) Legacy persistence can still erase guarded evidence. A delayed PUT carrying an old resourceVersion should conflict. A stale queued payload taking a new version later may succeed.
- H6 (known limitation) Index churn may invalidate a token and supplied refs may be unrelated. Neither alone implies data corruption.
- H7 (performance) Direct persistence increases acknowledgement latency versus legacy. Measure end-to-end separately.

[Reporting-service supplement](REPORTING-PROTOCOL.md) · separate request numbering, hypotheses, schedule and scoring frozen before the additional runs.
