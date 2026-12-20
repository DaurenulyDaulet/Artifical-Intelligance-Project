# Local trust model

Use only fictional data and authorized code. Keep the API on loopback. There is no authentication. Other local users with access to the port can see reports and create jobs. Host and origin checks are defense in depth.

The trusted Compose controller has the Docker socket, which gives substantial control over the host. Use a disposable dedicated VM with no valuable credentials for sensitive deployments. Never mount the socket in a runner. The trusted controller and its source must be protected. Do not expose this service through a public reverse proxy.

Each demo run uses --network=none, a read-only root, non-root postgres, no capabilities, no new privileges, bounded memory, CPU and PIDs, and a 160 MB tmpfs. No source volumes, secrets or host credentials are passed to the runner. The temporary cluster trusts local clients only inside its isolated namespace. The tenant header is a synthetic fixture, unsuitable as production identity. Missing Docker yields failure or inconclusive evidence. There is no host fallback.

ZIP processing is in memory. It rejects absolute and parent paths, symlinks, encrypted entries, unknown compression, archives beyond 2 MB, entries beyond 200 KB and counts above 100. No extraction to disk occurs. AST parsing still consumes host resources. Never submit secrets. Predicate fragments and file names persist in reports. HTML content is escaped and scripts are blocked. Delete old reports manually with the service stopped.

Retention, parser CPU, Docker daemon failures and supply-chain compromise remain risks. Output is trimmed to 6000 characters after collection for the fixed fixtures. Abrupt termination can leave a container until it exits. Review Docker state after interruptions. Docker alone cannot guarantee isolation.
