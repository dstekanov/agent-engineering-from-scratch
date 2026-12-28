# 007 MRE · Evidence inventory and verification method

[Results](RESULTS.md) · [Offline receipt](receipt.json) · [Environment and provenance](environment.json) · [Stored file hashes](files.sha256)

## Chain of custody

The earlier launcher ran five processes against the same stock binary from a clean sparse checkout at `70f898bf8eff1f8ad89251e76af8bb4d554d444b`. Only the MRE README, [driver](reproduce.py), [fixtures](turns.json) and [input hashes](inputs.sha256) were checked out. No original 007 captures were present in that working tree. The original run directory contained four files per invocation. Before review, all 20 were copied, byte-compared, hashed and made read-only in a separate backup. Source files were left intact. The hashes establish identity from preservation onward. No signed execution-time attestation exists.

Manual inspection covered all JSON keys and distinct text values, fictional identities, synthetic prompts, generated result IDs, time, exit and console files. Secret scanning also covered the uncompressed backup. No redaction was necessary. The collector omitted headers, real credentials, machine paths, databases and service logs. JSON was compressed losslessly without original filenames or timestamps. Its decompressed bytes and all plain sidecars match the [original file digests](evidence/originals.sha256). The [MRE manifest](files.sha256) covers stored bytes including the compressed versions and excludes itself.

|Invocation|Observed states and provider events|Console|Wall and CPU|Driver exit|
|---|---|---|---|---|
|Primary 1|[JSON](evidence/trial1.json.gz)|[Text](evidence/trial1.txt)|[Time](evidence/trial1.time)|[Exit](evidence/trial1.exit)|
|Primary 2|[JSON](evidence/trial2.json.gz)|[Text](evidence/trial2.txt)|[Time](evidence/trial2.time)|[Exit](evidence/trial2.exit)|
|Primary 3|[JSON](evidence/trial3.json.gz)|[Text](evidence/trial3.txt)|[Time](evidence/trial3.time)|[Exit](evidence/trial3.exit)|
|Mixed profile|[JSON](evidence/tokens.json.gz)|[Text](evidence/tokens.txt)|[Time](evidence/tokens.time)|[Exit](evidence/tokens.exit)|
|Fixed share|[JSON](evidence/sender.json.gz)|[Text](evidence/sender.txt)|[Time](evidence/sender.time)|[Exit](evidence/sender.exit)|

## Independent checks

The offline calculation read saved files directly without importing or invoking the driver. No new evaluator work occurred.

1. Compare the input manifest and each report's driver, fixture and binary SHA-256 to the retained files. Inspect the binary's embedded Go revision, clean-build flag and platform. Compare the source HEAD, peeled release and dependency file hashes with [007's environment](../environment.json). Check the five fixture objects against the original frozen inputs. Six distinct chat traces cover five exports.
2. Serialize each export as sorted, compact JSON and hash it. Match all 48 steps to the requested schedule and successful acknowledgments. Accumulate user inputs by session from the OTLP spans. Compare them to the ordered Jev inputs in each pass, including repeated earlier turns.
3. Slice provider events at each snapshot's cumulative request index. Check timestamps inside the corresponding interval, answer flags and request family. Count Jev entries and separately sum judge usage. Compare cumulative totals to each pre-stop meter. Check session, profile, coverage, cost, tenant and lane against the projected row after each pass.
4. At each of 12 restarts, compare provider counts, rows and historical result IDs. Compare the new meter with the sum of surviving rows, then with cumulative usage. For uninterrupted controls compare against live usage. A diagnostic check initially applied the row sum to the control too. Its six live calls and three stored calls exposed that incorrect assumption. The corrected review distinguished the two cases without changing any record.
5. Match paired prehistories and probe payloads, count post-intervention dispatches and reconcile skip counters and final meters. Compare normalized primary arms across trials. Check all five JSON outcome summaries against the calculations, console lines, timestamps, timings, process exits and launcher options.

**Verified totals** across 16 arms are 76 Jev and 12 judge requests, 1,200 reported synthetic judge tokens, 48 distinct result IDs and 28 successful child exits. Primary runs contributed 57 Jev requests. The optional comparisons contributed 19 more plus all judge requests. Request and result totals use different units.

## Evidence boundaries

The reports retain parsed fields, user inputs and provider hashes. Full provider bytes are absent, so the hashes can be compared across arms but cannot be recomputed from these reports. No raw status responses, sampling decisions beyond recorded counters, shutdown signal logs or SQLite archives were retained. Zero outstanding reservations, metric success, the runtime day label and effective caps were assertions in the frozen driver. The retained observations show times, configured limits and held reservations. Process TZ, regression mode, loopback routing and host versions also rely on the inspected driver, launcher and execution notes. The local launcher and binary remain outside the research import. No independent network trace or billing record exists.

The [published parent manifest](https://github.com/dstekanov/agent-engineering-from-scratch/blob/b0032457346c51485359303a204c378372d1a364/research/memory-quality/experiments/007-ego-budget-accounting/files.sha256) remains available at its original commit. The current parent manifest changes only the README digest to account for new navigation and publication status. All 298 other hashes remain identical. The standalone evidence has its own manifest.
