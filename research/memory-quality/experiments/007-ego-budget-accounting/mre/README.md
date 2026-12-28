# Does a restart give EGO another Jev allowance?

**Verified on v0.11.0.** Three primary trials each restored two of three calls after growth. At cap six only the restarted system sent a seventh request. All three split controls preserved spend. Median elapsed time was 39.084 seconds.

[Execution summary](RESULTS.md) · [Accounting and regression criteria](ACCOUNTING.md) · [Evidence inventory](ARTIFACTS.md) · [Independent receipt](receipt.json) · [Environment](environment.json)

Run one command with a stock EGO executable. Only [reproduce.py](reproduce.py) and [turns.json](turns.json) are needed. No API key, model service, Python packages, existing server or research history required.

## Run from this directory

Use Python 3.10+ with SQLite, a POSIX host with loopback networking, and a stock EGO binary. For the original version, Git and a Go launcher able to select Go 1.27.5 can prepare it in a temporary directory. This step may download public sources and modules.

```sh
work=$(mktemp -d)
git clone --no-checkout https://github.com/triageagent-dev/ego.git "$work/ego"
git -C "$work/ego" checkout --detach fdbc73d32bfe246192941e6fba7fc374e4cdd0d1
(cd "$work/ego" && go build -mod=readonly -trimpath -o "$work/ego-bin" ./cmd/ego)
```

Leave several minutes before UTC midnight. The standalone command is

```sh
python3 -I reproduce.py "$work/ego-bin" --out "$work/result.json"
```

Use a fresh output filename each time. No existing report is overwritten. Each system gets an empty temporary home, a fresh SQLite archive, private ingestion token, generated config, ephemeral loopback ports and its own deterministic evaluator. Only EGO writes its database. The driver reads it in read-only mode. On restart it reuses the directory, token and config. It sends SIGTERM and requires a zero exit. The provider stays alive across restart. Temporary service files are cleaned on exit. Keep the report if needed, then remove the temporary build directory you created.

**Interpretation.** COMPLETE means observations were obtained. DEFECT_REPRODUCED means a preserved-spend or admission check failed with valid controls. EXPECTED_BEHAVIOR means the tested invariant held. Both exit 0 in observation mode. Append `--regression` to exit 1 on the defect. INCONCLUSIVE (including a failed split control) or ENVIRONMENT_ERROR exits 2. Inspect the error and partial observations before retrying. A changed status contract, schema, sampling or evaluator protocol may require adapting the harness.

## Comparison fixed before execution · 007 MRE

[Upstream daily accounting](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/online-evaluation.md#L51-L65) counts requests sent, including retries, and restores today's sender usage. **Within one UTC accounting period a graceful restart should preserve settled online evaluation usage under unchanged configuration with retained evidence.** This is the testable implication of those rules. The estimate is an admission check. A successful score or a saved result is not the unit of cost.

|Case|Synthetic session inputs|Expected observation|
|---|---|---|
|A · growth|A1 then A2, two distinct traces under br-A|One request, then two. Three settled and three restored.|
|B · enforcement|Two isolated systems each score A1, A2, A3. Restart only the second. Both receive P1.|Six requests each. At cap six both should skip for `budget` and send no probe request.|
|C · negative control|A1 then both turns of br-B in one B12 export|Same two passes and three requests as A. Separate current records. Three restored.|

Hypothesis from earlier measurements: A loses the first cost, B admits the probe only on restart, C preserves usage. Require three complete clean repetitions of each on the pinned build. A changed EGO main requires its own series. Reject mixed UTC dates, unexpected skips, unmatched histories or new work on restart. Inspect contradictory results before a recommendation. The script runs A, C, then the two B systems serially. Trial repetitions can run independently.

The fixture is a standalone subset of 007 synthetic inputs. Each invocation has its own trace, completed root, model and tool spans. Fixed span timestamps establish order. The engine dates evaluations using its clock. The evaluator returns 0.9 regardless of content. This tests accounting only. The driver checks the actual user inputs and provider count per pass, status deltas, result IDs and coverage. It waits for wire activity or a skip, holds the response for a reservation observation and waits for the committed row. Timeouts are errors. No fixed delay establishes completion.

B uses a fresh parcel profile for P1 on both sides. Neither has learned a parcel estimate. Three units are needed for a cold reservation on this build. A one-unit gap alone would not demonstrate changed admission. Compare identical config, input hashes including P1, ordered provider hashes, pre-probe rows and counters. A high sampling rate, no profile daily cap, distinct fingerprints, sender share 1, one tenant, one metric and process TZ=UTC isolate spend. The refused estimate is inferred from source. The accepted reservation is observed. The measured increment can differ from that reservation.

## Optional checks

Run independently with a new output file. These leave the primary workload unchanged.

```sh
python3 -I reproduce.py "$work/ego-bin" --mode tokens --out "$work/tokens.json"
python3 -I reproduce.py "$work/ego-bin" --mode sender --out "$work/sender.json"
```

Tokens repeats A/C with a local Gemini-format evaluator reporting 100 tokens per response and a nonfunctional dummy key. Sender repeats B with an explicitly provisioned fictional sender and a fixed 0.5 share of 12. Global capacity suffices on both sides. Sender enforcement is inferred from admission, without a direct sender balance API. The child environment excludes inherited keys and uses loopback evaluator URLs and closed external proxy settings. Use the reviewed stock binary.

The JSON includes UTC times, input and executable hashes, per-arm configuration, OTLP acknowledgements, ordered provider events, held reservations, skip counters and snapshots before and after the intervention and after the probe. Row columns are session, profile, invocations, Jev calls, judge tokens, tenant and lane. Only synthetic inputs and outcome identifiers appear. No raw headers or archives are needed.
