# Deploy RetryToll

The [existing public site](https://retrytoll.sharpcucumber512.chatgpt.site/) stays available during migration. The frontend and API can run separately. The public replay uses recorded development receipts. Custom checks run locally by default. On retrytoll.vercel.app the optional Railway server mode sends the policy and all candidate responses through Vercel to an isolated in-memory simulation. Each approval recomputes the preview. Private task approvals remain operator-only. The API is for trusted programmatic integrations and uses simulated credits. No wallet is needed for these deployments.

## Vercel

The [public frontend](https://retrytoll.vercel.app/) builds from the repository root on main. Use the Other preset. The [Vercel configuration](vercel.json) runs `python3 export_demo.py dist`, publishes dist, sets browser headers and redirects /demo.mp4 to the original recording. Keep the original video host online. The static frontend needs no credentials. Keep the private API and all reviewer credentials separate.

## Netlify

[Import the GitHub repository into Netlify](https://app.netlify.com/start/deploy?repository=https://github.com/Tajudeeen/RetryToll). Use the repository root on main. The committed [netlify.toml](netlify.toml) sets the build to `python export_demo.py dist` and publishes only `dist`. No environment credentials are needed. Choose a site name that Netlify confirms is available. Verify all five routes directly after publishing.

- `/` shows the decision example.
- `/trial/` runs new checkout tests, compares the decision and reads local pilot reports. Saving a review explicitly stores a single test snapshot in local storage. Clear it on shared devices. The optional post-run form sends role, recent overrun and pilot interest to POST /backend/v1/feedback. GET /v1/operator/feedback is available only at the Railway API with the operator credential. It is excluded from Vercel rewrites. Public responses are unverified. The counter table has a fixed set of keys, but public traffic still consumes compute.
- `/workspace/` supports a pause at 3,000 and a completed repair at 5,000 development shannons.
- `/tasks/` offers local and Railway checks. Verify the proxy with GET /backend/health and POST /backend/v1/preview. No private routes are proxied. Names and summary information stay in that browser's history.
- `/payments/` displays the private lab capture. The video link redirects to the original hosted MP4. Keep that source online.

The static build does not include database files, lab code or server secrets. No catch-all redirect is needed. Do not point the public build at the private lab. To verify a local export run `python -m unittest tests.test_deployment`. For browser testing see [release checks](RELEASE.md).

## Railway

Create one service from the root of the same GitHub repository. [railway.toml](railway.toml) selects [api/Dockerfile](api/Dockerfile). Attach a persistent volume at `/data` before launching. Railway supplies RAILWAY_VOLUME_MOUNT_PATH. The service also accepts RETRYTOLL_DATA_DIR for a standalone installation. Use a single replica with this SQLite implementation.

Set RETRYTOLL_OPERATOR_TOKEN **only in the server and trusted reviewer environment**. Generate a fresh value with a password manager or `python -c 'import secrets; print(secrets.token_urlsafe(32))'`. Never put it in a browser bundle, screenshot or Git. The service refuses to start without a token and an existing data directory. It listens on PORT and exposes `GET /health`. Use an HTTPS domain for remote clients. Confirm Railway pricing and resource usage before enabling continuous hosting.

### Run the backend locally

Use Python 3.12 and a virtual environment from the repo root. The smoke exercise starts its own server twice and uses disposable credentials and data.

```bash
python -m pip install -r api/requirements.txt
python api/smoke.py
mkdir -p /tmp/retrytoll-data
export RETRYTOLL_DATA_DIR=/tmp/retrytoll-data
export RETRYTOLL_OPERATOR_TOKEN="$(python -c 'import secrets;print(secrets.token_urlsafe(32))')"
python -m gunicorn --no-control-socket --bind 127.0.0.1:8080 --workers 1 --threads 4 'api.service:create_app()'
```

### Client walkthrough

Run the following in a trusted operator shell with the same token available. Use the example URL only on loopback. Substitute the deployed HTTPS origin for a hosted run. Keep the credential file outside the repository.

```bash
umask 077
export RETRYTOLL_URL=http://127.0.0.1:8080
credentials=$(mktemp)
echo '{"cap":300,"price":100,"max_calls":3,"review_after":2,"fields":["ticket","priority"]}' |
  python api/client.py create > "$credentials"
task=$(python -c 'import json,sys;print(json.load(open(sys.argv[1]))["task"])' "$credentials")
export RETRYTOLL_AGENT_TOKEN=$(python -c 'import json,sys;print(json.load(open(sys.argv[1]))["agent_token"])' "$credentials")
echo '{}' | python api/client.py check --task "$task" --operation proposal1
echo '{"ticket":"T7"}' | python api/client.py check --task "$task" --operation proposal2
echo '{"ticket":"T7","priority":"high"}' | python api/client.py check --task "$task" --operation proposal3
```

The third check returns HTTP 409 and a nonzero CLI exit. The remaining 100 credits are still available. The operator reviews the candidate and submits it explicitly. The agent receives only its task ID and task-specific token. Run the agent in a separate process without the operator token.

```bash
echo '{"ticket":"T7","priority":"high"}' | python api/client.py approve --task "$task" --operation proposal3
python api/client.py report --task "$task"
```

The API accepts POST /v1/tasks and POST /v1/tasks/{id}/check or /approve or /reject, and GET /v1/tasks/{id}/report. Checks take an operation label and a candidate string. Approval dispatches the exact candidate submitted by the reviewer. A request that reaches the review gate stores its operation, input digest, price and tool. The operator can only approve that exact request. To reject, send the operation and digest to /reject or use the [reviewer terminal](OPERATIONS.md). A completed operation returns its cached result only for the same input, including whitespace. Use a new ID for a new attempt. Do not retry blindly after a connection failure.

This pilot stores the policy, hashed task credentials, input digests, per-call metadata and validation outcomes. It does not store the candidate string. Treat field names, labels and digests as sensitive. The service validates one candidate per request. Caller code decides when to stop after success. It has no public signup, billing, user management, per-agent token revocation UI or automatic recovery of uncertain charges. Keep access restricted and arrange backups before relying on the ledger.

## Hosting references

[Netlify build configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration/) · [Railway configuration](https://docs.railway.com/reference/config-as-code) · [Railway volumes](https://docs.railway.com/volumes) · [Railway health checks](https://docs.railway.com/deployments/healthchecks)
