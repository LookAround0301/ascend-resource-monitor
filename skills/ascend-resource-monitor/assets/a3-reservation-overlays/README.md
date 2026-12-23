# A3 site-specific reservation overlays

These files record the tested A3 queue integrations. They are site-specific snapshots, not drop-in replacements for a different deployment. Preserve the live configuration, node collection, authentication, site-specific takeover policy, and any subsequent changes. Compare and merge with the actual runtime before deploying; back up the files, configuration, and a consistent database snapshot, run isolated tests, then perform a health check. Do not restore an old database over newer reservations.

- `103`: 101/103 queue, 16 cards per node; normal tasks up to two hours, Beijing 02:00–09:00 night boundary; keeps extended employee IDs, Russian UI and read-only container control.
- `140`: 139/140 queue, 16 cards per node; normal tasks up to two hours, Beijing 00:00–09:00 night boundary; preserves the existing site takeover behavior.
- Agent endpoints, collaborator management and notification feeds require the existing compatible runtime and explicit settings; see the unified `npu-reservation` skill and existing WeLink hub documentation. Export tokens are generated and stored locally, not included here.
- The three-miss rule starts counting existing reservations from the migration baseline rather than canceling based on earlier misses. Group violation alerts require an active reservation; repeated extensions notify from the second extension. Test and verify actual messaging delivery per environment.
- Test fixtures operate on temporary databases and mock messaging; never run mutation tests on production data.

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
