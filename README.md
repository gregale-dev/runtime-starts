# Fresh processes and requests after parking

Gregale ran two distinct experiments against four small servers. All serve the same seven-byte body, `harbor` plus a newline, for `GET /sample`. The public CSVs contain synthetic requests and no app IDs or IP addresses. Times in data files use UTC.

## Recompute the published results

Run `python3 analyze.py data` in a copy of this directory. It validates the captured rows, recomputes the medians and ranges, combines the individual hosted CSVs and draws the paired chart using only Python’s standard library. The script refuses incomplete or inconsistent rounds. The published set uses 25 rounds per process and eight pairs per hosted revision. No samples were trimmed.

## Collect a new local sample

Use Python 3.10+, Node, Go and Rust on a Mac or Linux system. The recorded versions and the randomization seed are in [data/local.json](data/local.json). The Python and Node servers use the standard HTTP libraries. The Go server uses net/http. The Rust example is a small blocking TCP responder that accepts the test requests. It is suitable only for synthetic tests, with no production protocol or concurrency guarantees.

```sh
python3 local.py repeat
```

The script compiles Go and Rust before starting the timer. It runs one unmeasured launch per server and shuffles the four servers in each measured round. Each child starts a new process on a loopback port assigned by the OS. The clock starts immediately before process creation.

- `listen_ms` ends when the parent reads the port number emitted after binding.
- `first_body_ms` ends when the client has received the full HTTP 200 body on a new local connection. Both columns start at the same instant.
- The child exits after each sample. File and OS caches remain available. There is no container startup or internet path here.

## Collect a new hosted sample

Use a signed-in [Gregale CLI](https://gregale.dev/docs/cli) on PATH and review your allowance first. Use a new disposable public app with 512 MB, one vCPU, no minimum instances and warm snapshots disabled. Use only your own disposable app. The collector explicitly parks all its instances before each pair.

```sh
APP=runtime-demo-$(date +%s)
RUNTIME=node
(cd "src/$RUNTIME" && gregale --non-interactive --json deploy --source=worktree --name "$APP" --no-require-authn --rollout immediate --wait) > /tmp/"$APP-$RUNTIME".json
APP_ID=$(jq -er '.app_id' /tmp/"$APP-$RUNTIME".json)
RELEASE=$(jq -er 'select(.status == "live" and .traffic_percent == 100) | .id' /tmp/"$APP-$RUNTIME".json)
python3 hosted.py "$RUNTIME" "$APP" "$APP_ID" "$RELEASE" "repeat/$RUNTIME.csv" --park-demo
```

Repeat from the `RUNTIME=` line for python, go and rust, using the same disposable name. Keep the new JSON receipts private and outside the repository. Check `$APP`, delete the demo with `gregale app delete "$APP"` and run `python3 analyze.py repeat`.

Each block starts with an unmeasured HTTP request. The collector checks app sizing and verifies the active deployment. After parking, it waits until the current revision has a parked entry with zero resident instances. It times a fresh HTTPS GET through the complete 200 body. It then verifies a single running instance of the same revision and times a second fresh connection. Both timers include connection and TLS setup, network transit and application processing. CLI calls and waiting between requests are excluded.

- `before` and `after` count resident instances immediately before and after the first request.
- `prior_stamp_preserved` compares the first response’s process-start marker with the previous response. `pair_stamp_equal` compares the two responses in that pair. A snapshot can preserve the marker. A changed marker alone cannot identify a cause.
- `median_pair_difference_ms` is the median of the first time minus the second time for each pair, including negative differences if present.

These are small, sequential samples from one client to a single US app. They do not isolate platform overhead, establish a cold microVM boot or predict a production workload. The hosted Dockerfiles use version tags. Rebuilds may pick up later patches. Treat local and hosted results as separate datasets.
