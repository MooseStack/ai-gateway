---
title: "3. Operations"
permalink: /operations.html
---

# 3. Operations

## Reload configuration

After editing `.env` or a gateway template, recreate the affected containers:

```bash
bash podman-down.sh bifrost
bash podman-up.sh bifrost
```

Omit the target to reload all three. Use both commands: `podman-up.sh` alone
reuses existing containers and their original environment.

Startup renders templates into `.generated/`. Credentials stay in `.env` and
are referenced by environment variable. Use unquoted `KEY=value` entries;
the file is read as data, never executed.

| Template | Purpose |
| --- | --- |
| [gateways/litellm/config.yaml](https://github.com/MooseStack/ai-gateway/blob/main/gateways/litellm/config.yaml) | Model aliases, fallbacks, token budget |
| [gateways/praxis-ai/config.yaml](https://github.com/MooseStack/ai-gateway/blob/main/gateways/praxis-ai/config.yaml) | Translation filters, routes, credentials, retries |
| [gateways/bifrost/config.json](https://github.com/MooseStack/ai-gateway/blob/main/gateways/bifrost/config.json) | Local models and unavailable provider; live aliases are generated |

### Gateway authentication

All three gateways require `GATEWAY_KEY` for inference, including local models.
Set it in `.env` and recreate the containers as above. Older files without this
setting use `sk-bf-shared-gateways-key123`.
Use the same key for all three gateways. Bifrost requires the `sk-bf-` prefix
and accepts the key directly in `x-bf-vk`.
The CLI reads the same file; a shell override changes only the client credential.

Ports bind to localhost. The shared default is public and doubles as LiteLLM’s
master key. Use it only for this local demo, not as a production client key.
Cloud credentials such as `OPENAI_API_KEY` belong on the gateway, not in client
request headers.

### LiteLLM Admin UI

LiteLLM includes an [Admin UI](http://localhost:4000/ui) for managing models,
keys, and spend. Startup launches PostgreSQL using
`registry.access.redhat.com/hi/postgresql:19` in `gateway-litellm-db` and connects
LiteLLM via `DATABASE_URL`. The database is available only on the demo container
network; its port is not published to the host.

Database files persist in the `gateway-litellm-db-data` Podman volume.
`podman-down.sh litellm` removes both containers and preserves the database volume.
The database uses username `demo`, password `demo`, and database `litellm`
for local demo use.

To discard the saved database and initialize it with the current credentials:

```bash
bash podman-down.sh litellm --purge
bash podman-up.sh litellm
```

This permanently deletes LiteLLM's database contents, including UI settings,
keys, and spend history. Omit `--purge` to preserve them.

If the volume was initialized with the previous `litellm` user, migrate the
login before recreating the containers (database contents are preserved):

```bash
podman exec gateway-litellm-db psql -U litellm -d litellm -c "CREATE ROLE demo WITH LOGIN SUPERUSER PASSWORD 'demo';"
bash podman-down.sh litellm
bash podman-up.sh litellm
```

Sign in with username `demo` and password `demo`, as set by
[the LiteLLM launcher](../gateways/litellm/start.sh). The launcher sets these UI
credentials explicitly, overriding any `UI_USERNAME` and `UI_PASSWORD` in `.env`.
Startup prints the UI URL and login after LiteLLM is ready. Praxis startup prints its
API URL; no Praxis web UI or login is configured in this demo.

### Bifrost UI storage

Bifrost's UI uses SQLite in the `gateway-bifrost-data` Podman volume, which
survives `podman-down.sh`. The generated config seeds the database at startup;
UI edits persist unless the corresponding file configuration changes. Request
logging is enabled, with logs stored in `/app/data/logs.db` on the same volume.
New demo requests appear in the dashboard at <http://localhost:8081/workspace/dashboard>
and the UI's Logs view, including request/response content and token usage.
Requests made while logging was disabled are not
backfilled. After changing the template, recreate Bifrost with
`bash podman-down.sh bifrost` followed by `bash podman-up.sh bifrost`.

Use `bash podman-down.sh bifrost --purge` to delete Bifrost's saved UI data.
Use `bash podman-down.sh --purge` to delete both gateways' saved volumes.
Only the selected gateways' volumes are removed; images and `.env` are kept.

Sign in at <http://localhost:8081> with username `demo` and password `demo`.
Startup prints the UI URL and credentials from the generated config after Bifrost is ready.
These shared credentials are for local use only.

## Troubleshoot

| Symptom | Check |
| --- | --- |
| Connection refused | Run `bash podman-up.sh`; wait for readiness |
| HTTP 401/403 | Check `GATEWAY_KEY` and any shell override first, then the provider key and model access; recreate containers after edits |
| Startup timeout | `podman logs gateway-bifrost` (or `gateway-litellm`, `gateway-praxis`) |
| First start is slow | Images download; Bifrost may refresh its model catalog |
| No visible Praxis retry | The working endpoint may be selected first; inspect logs |
| Bifrost limits returns 200 twice | Check that governance is enabled and chat-2 reports total token usage |

Shutdown preserves the tracked configuration files in `.generated/`. Stopping the
last gateway removes the local model containers and the network. The next startup
regenerates the configs; changes to model names or deployment aliases can appear in Git diffs.

## Publish GitHub Pages

In repository **Settings → Pages**, choose **Deploy from a branch**, then select
your branch and **`/docs`**. Commit and push the documentation first.

The site uses Jekyll with a shared layout and feature navigation. If hosted under
a different repository or domain, update `url` and `baseurl` in [_config.yml](https://github.com/MooseStack/ai-gateway/blob/main/docs/_config.yml).
