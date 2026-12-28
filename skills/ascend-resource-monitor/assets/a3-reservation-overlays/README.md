# A3 site-specific reservation overlays

These files record the tested A3 queue integrations. They are site-specific snapshots, not drop-in replacements for a different deployment. Preserve the live configuration, node collection, authentication, site-specific takeover policy, and any subsequent changes. Compare and merge with the actual runtime before deploying; back up the files, configuration, and a consistent database snapshot, run isolated tests, then perform a health check. Do not restore an old database over newer reservations.

- `103`: 101/103 queue, 16 cards per node; normal tasks up to two hours, Beijing 02:00–09:00 night boundary; keeps extended employee IDs, Russian UI and read-only container control.
- `140`: 139/140 queue, 16 cards per node; normal tasks up to two hours, Beijing 00:00–09:00 night boundary; preserves the existing site takeover behavior.
- Agent endpoints, collaborator management and notification feeds require the existing compatible runtime and explicit settings; see the unified `npu-reservation` skill and existing WeLink hub documentation. Export tokens are generated and stored locally, not included here.
- The three-miss rule starts counting existing reservations from the migration baseline rather than canceling based on earlier misses. Group violation alerts require an active reservation; repeated extensions notify from the second extension. Test and verify actual messaging delivery per environment.
- Test fixtures operate on temporary databases and mock messaging; never run mutation tests on production data.

## Capacity cards and local storage

Both A3 dashboards show usage and available space for each node's `/home` and one card each for `/mnt/share`, `/mnt/data_all` and `/mnt/weight`. The central server's `/mnt/data1` stores the monitoring data. It has no dashboard card or disk alert.

Run `python disk_dashboard.py overview.json overview.capacity.json` in a private work directory with the script and a copy of the site dashboard. Review the rendered file before replacing the provisioned dashboard. See [A3 storage and dashboard deployment](storage.md) for the supported layouts, upgrade checks, systemd drop-ins and rollback.

## Separate personnel service on 139/140

The 140 overlay has two host services. The non-login account `am-roster139140` owns the personnel directory and runs `roster_agent.py`. The workload service reads that directory through a read-only mount. Both use the existing `guard.owners_file`. The administrator page and queue use the same dedicated mTLS URL for `/roster` and `/roster/remove`. Existing workload URLs still serve the guard switch, container-specific exemptions, process queries and manual controls. An unavailable personnel service blocks whitelist checks. No request falls back to a privileged writer.

The following upgrade is specific to the existing 139/140 layout. Preserve the site's manual control modules and the shared A5 runtime. Keep credentials and rendered files on the hosts.

1. On each node, back up the current service definition, drop-ins, code, ACLs and configuration. Record the live roster digest and guard settings. Use the SQLite backup API for the queue on the center. Verify the dedicated account owns `data/personnel` and `logs/personnel` (0700), the roster file is 0600, and the account can read the existing node certificate, key and CA. Keep the historical audit files in place. New personnel writes append to `logs/personnel/audit.jsonl`.
2. Run `140/render_roster.py` on each node with `--agent` pointing to the current control JSON, `--root` to the site directory, `--runtime` to the control Python directory, `--workdir` to an empty, dedicated monitor subdirectory, and `--output` to a new private directory. On the center include `--proxy` with the current queue proxy JSON. The service privately bind-mounts the empty directory over its parent inside the service namespace. Use a parent reserved for the work area. Verify port 18085 is free on the internal interface or choose the same free `--port` on both nodes. Keep the existing control port and client authentication settings.
3. Install `140/roster_agent.py` next to the existing `personnel_roster.py` and `control_common.py`. Install the rendered `roster.json` in the site's `config` directory with owner root and group `am-roster139140` (0640). Install the rendered roster service in `/etc/systemd/system`, reload systemd and enable it with `--now`. Verify the service user and working directory, denial without a client certificate, and equality of the new and old mTLS snapshots on both nodes. Test writes only on temporary files.
4. On the center install `140/agent_url.py`, `140/control_proxy.py` and `140/queue_http.py` in the proxy runtime. Install the rendered proxy JSON with the original permissions and restart only the proxy. Verify the admin list, anonymous denial, guard status and queue state. The proxy is the only production writer client. Keep it on one set of endpoints at a time.
5. On each host in turn, update the control runtime's `container_agent.py` from `140` and install the rendered `80-roster-readonly.conf` under `ascend-a3-139-140-control.service.d`. Reload systemd and restart the control service. Check that its `/roster` endpoints now return 404, the guard still reads the roster and normal control routes remain available. Remove only the temporary named root write ACL on the personnel directory if present. Verify the directory is 0700 and recheck temporary writes as the dedicated user.

For rollback restore the original control agent, writable path configuration and saved ACLs first. Verify its endpoints before restoring the old proxy files and configuration. Stop the dedicated service only when the proxy no longer needs it. Preserve newer roster entries, audit logs, guard state and queue data throughout. The overlay integration tests exercise both agent boundaries, the management API and queue login with two temporary rosters.

## Reservation editing and preferences

Use the site directory ahead of `../runtime` when assembling a **private copy** of the A3 runtime. Keep the shared A5 runtime unchanged. Both sites need the base runtime's verified-name login support and the corresponding agent and monitoring modules. The 103 overlay also handles extended identifiers in the store and personnel roster.

- Owners can change the machine, total card count and duration on queued or ready requests before a scheduled start or takeover. Edits keep queue order, check the current offer ID and replan allocations. A3 requests do not require a purpose.
- “保存个人偏好” saves the selected half-hour slots and avoidance mode for the current account. A new ordinary request inherits those preferences. “整段任务避开” applies to the full interval, including extensions. Start-only mode checks the start time.
- Set `task_queue.require_personnel_whitelist` to `true` on both A3 deployments. Login requires matching employee IDs and names on both nodes of the selected queue. Reservation writes recheck the rosters even for existing sessions. Logging in with the verified roster name repairs a legacy account name while preserving ownership.

## Node loans

Configure the same time zone and matching `node_unavailability` rules in the proxy's `task_queue` and the affected node's `guard`. Give each guard only its own node's rules. Keep live dates, credentials, roster data and database snapshots in the deployment environment. The example uses synthetic dates.

```json
{
  "timezone": "Asia/Shanghai",
  "node_unavailability": [
    {
      "node": "node-101",
      "from_date": "2030-01-01",
      "through_date": "2030-01-03",
      "start": "10:51",
      "end": "24:00",
      "continuous": true,
      "reason": "机器外借"
    }
  ]
}
```

A continuous loan starts once and ends at local midnight after the inclusive `through_date`. Use `end` of `24:00` for this mode. For a recurring daily window, omit `continuous` and specify a same-day interval such as `08:00` to `14:00`. During a loan the scheduler excludes the affected cards, the monitor labels them unavailable and the guard pauses automatic enforcement without changing its saved switch.

## Card ranges and live container status

Both site tables group consecutive cards per machine for planned and actual allocations. A partial allocation can read `0-7卡` or `0-3、6、8-11卡`. A full node still reads `整机`. Formatting sorts a copy of the IDs and leaves scheduling data unchanged.

The A3 process exporter matches eligible guard records to the local Docker inventory by full container ID. It reads the current name and state of running and stopped containers every ten seconds. A successful refresh removes deleted IDs from the table. A replacement with the same name has its own ID. The exporter keeps the original guard metric, persistent records and whitelist behavior intact.

1. Update the process exporter on both nodes using the matching site directory. Keep the existing `--guard-state`, metric prefix, service identity and access to the local Docker socket. Verify `ascend_container_guard_docker_read_success` and `ascend_container_guard_state_read_success` are both 1 on each node. Substitute the configured metric prefix if needed.
2. From this directory, render a separate copy of the site's current dashboard with `python guard_dashboard.py overview.json overview.live.json`. Use a work directory outside the Grafana provisioning folder. The renderer accepts the two A3 dashboard UIDs, preserves the management link and node filter, and refuses to overwrite an output file.
3. Review the result, back up the original dashboard and replace the provisioned file. The table queries `ascend_container_guard_live_info` and separates **运行状态** from **最近拦截结果**. The original `ascend_container_guard_info` retains the historical view. To revert, restore the dashboard before reverting the exporters.

If a Docker query fails, the exporter shows the last confirmed matches as **待核实** until a successful refresh. The cache is in memory. After a cold start, the live table stays empty until the first successful Docker query. Check the Docker read metric before interpreting an empty table.

Run `python tools/check.py` from the repository root. The A3 overlay checks use separate interpreters, temporary databases and mock roster and Docker responses for both sites. Install Node.js to exercise card formatting.
