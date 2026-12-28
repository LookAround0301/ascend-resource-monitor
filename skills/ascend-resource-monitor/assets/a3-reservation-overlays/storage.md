# A3 storage and dashboard deployment

The dashboard and service changes are independent. Both tools render new files offline. They leave live services, reservations, databases and the shared A5 runtime untouched. Run them from this overlay in a private staging area. Keep rendered files and snapshots on the deployment host.

## Capacity display

Use `python disk_dashboard.py overview.json overview.capacity.json` with a copy of the provisioned A3 overview. The renderer handles the original 22-panel layout and the intermediate layouts with the two monitoring disk cards. Review the diff before replacing the provisioned file. Keep the backup and any staging files outside the provisioning directory.

The 25-panel result places the two home partitions and three shared volumes directly under the four host and NPU statistics. It keeps the queue, process and live container panels. Each card shows percentage used and space available to ordinary users. The free space reserved for the filesystem is excluded from the percentage denominator. No color thresholds or alert rules are installed.

| Mount | Scope | Source |
| --- | --- | --- |
| `/home` | One card per host in the current pair | ext4 |
| `/mnt/share` | One card per dashboard | NFSv4 |
| `/mnt/data_all` | One card per dashboard | GlusterFS |
| `/mnt/weight` | One card per dashboard | NFSv4 |

Check that both nodes report the same backing volume for each shared path. The GlusterFS server addresses can differ. The cards use the last valid node exporter samples within 90 seconds. Each shared card takes the higher usage ratio and lower available space across reporting nodes. It falls back to a single reporting node and shows missing data when neither reports. History follows the node filter, with one line per shared mount. Inspect the dashboard through its normal entry after Grafana reloads it.

The final overview has no dependency on the temporary monitoring disk panels or the `a3_monitor_data1_used_percent` recording rule. On installations with the interim disk warnings, remove only the `A3DiskSpaceWarning`, `A3DiskSpaceHigh`, `A3DiskSpaceCritical` and `A3DiskSpaceMissing` alerts from the `a3-local-disk` group. Preserve unrelated rules. Validate with the installed promtool, reload the matching Prometheus instance and wait for its next evaluation. Confirm the four alerts are absent in the rules API. Restoring a dashboard file does not restore alert rules.

## Local data directories

Each central node uses its own local mount. The two sites have independent service names and retention limits. Time and size limits apply concurrently.

| Site | Directory below the data parent | Prometheus loopback port | Time | Size |
| --- | --- | --- | --- | --- |
| 103 | `ascend-101-103` | 9091 | 30 days | 40 GB |
| 140 | `a3-139-140` | 9090 | 7 days | 5 GB |

The site directory contains `prometheus/`, `grafana/grafana.db` and `task-queue/queue.db`. The installer root still holds the existing binaries, configuration and logs. Keep the existing credentials, encryption key, permissions, listening addresses and service users.

Render one host at a time with its own paths. This example uses placeholders for an existing 103 installation.

```sh
python render_storage.py --site 103 \
  --root /home/example/ascend-monitor/ascend-101-103 \
  --data-parent /mnt/data1/example \
  --workdir /mnt/share/example/monitor-103 \
  --prometheus /home/example/ascend-monitor/ascend-101-103/opt/prometheus-build/prometheus \
  --output ./staged-103
```

The output contains four `85-monitor-data1.conf` drop-ins under matching service directories. Compare each against the effective unit including earlier drop-ins. Confirm the existing proxy already maps the dedicated empty work subdirectory read-only over its parent in the service namespace. Check that the selected Prometheus executable, flags and port match this deployment. Preserve additional local flags and required write paths when merging overrides. The proxy and export overrides reset their writable lists to avoid writable paths through symlinks.

## Cutover and recovery

1. Confirm the mount is local, writable by the intended service accounts and has room for the live data, snapshots and log replay. Record the active units, dashboard UID, scraper health, historical samples and current queue counts. Save original files, drop-ins and SQLite online backups. A backup on the same disk only protects against logical errors.
2. Handle each component separately. Pre-copy large files if needed. Stop the selected writer for the final copy and prevent any other writer from opening the database. Include the entire TSDB with its WAL, the Grafana data directory with plugins, and the whole queue directory with SQLite sidecars. Preserve ownership, permissions and required labels. Verify the cold copies against the sources before switching.
3. For the two SQLite directories, keep the original directories as offline backups and link the old `data/grafana` and `data/task-queue` locations to the verified new directories. Keep the Prometheus path explicit in its unit. Coordinate queue cutover with the local WeLink export job and wait for any active export to finish. Apply the proxy and export overrides together.
4. Install the reviewed drop-ins for the component being switched, reload systemd and start that component. Confirm the actual working directory, database paths and mount dependencies. Verify TSDB replay, recent and historical queries, Grafana database health, queue state and successful exports. Compare consistent SQLite snapshots using integrity checks and a row comparison of the original queue tables. Run write tests only against disposable fixtures.
5. If checks fail, preserve the current files and stop the affected writer before reverting its paths and unit settings. Reconcile changes since the snapshot first. Never overwrite newer bookings with an older copy. Verify the restored service before moving to the next component.
