# Unified reservations and the legacy per-node queue

For the current feature matrix, deployment sequence and upgrade checklist, see [the monitoring guide](monitoring-guide.md).

## Unified homepage reservations

For A5 deployments with `task_queue.midnight_separation: true`, the rules in this paragraph override the older time and normal-priority behavior described below. Night reservations can be submitted in advance, start from 00:00 until before 09:00 in the configured timezone, reserve fixed cards and end registration at 09:00. Ordinary registrations are truncated and released at the next 00:00; ordinary work cannot start from 00:00 until 09:00, and queued ordinary requests are retained at the former 09:00 reset. The mode suppresses normal-priority night rescheduling and retains strict night takeover. Configure strict nights, overtime control, and `night_carryover_cutoff_hour: 9`. Registration release alone does not stop a workload; night takeover still requires fresh inventory and can be blocked by uncertain ownership or a shared container.

When `task_queue.unified_queue` is enabled, use `queue_unified.py`, `queue_planner.py` and `queue_unified_ui.py` instead of the older whole-node workflow below. The default eight-card profile has separate machine and total-card selectors: choose a configured single node with 1–8 cards, or both nodes with 2, 4, 8 or 16 cards in total, split equally (1+1, 2+2, 4+4 or 8+8). A selected single node never falls back to the other node. Card IDs are chosen from available queue capacity, with up to four cards on each node kept in one four-card group. Manual start/finish does not execute or stop workloads. Duration uses hour and five-minute dropdowns. The UI requires at least five minutes; legacy minute-precision requests remain compatible. Normal jobs are limited to 2 hours and new night jobs to 13 hours; existing reservations retain their original duration.

The machine selector also offers **single node, any available** (`auto`), which lets the queue choose either node with suitable capacity. The new enqueue payload uses `machine` (`auto`, an exact configured node key, or `dual`) and `cards` (total count). Storage and planner `cards` remain the per-node count for dual requests, preserving earlier reservations. Older clients without `machine` keep automatic single-node selection and the original `dual: true, cards: 8` meaning of sixteen total cards. Do not reinterpret existing reservations during an upgrade.

Normal reservations must finish by 09:00 on the next calendar day in `task_queue.timezone`; delayed claims still respect that deadline. A normal reservation unable to start before the next 02:00 remains as standby and reserves no capacity ahead of night reservations. Replanning allows standby tasks to start if resources are released before 02:00. Normal offers expire no later than that 02:00 boundary and users receive a reminder every minute while waiting. The standby notice and suggestion to configure one's own agent for a night reservation are visible only to the owner; the queue does not configure agents or start workloads. Night reservations select a future start from 20:00 until before 09:00 and enter active registration when scheduled resources are allocated, with no claim window. The date defaults to today, with tomorrow also available; the start-hour list is restricted to valid future times. A night reservation may follow a normal or night reservation without a release buffer. Normal work still requires actual release. For night-to-night handoff, an expired active night reservation is released when its successor's calculated start is due, without checking processes; it is not preempted before its expected end. Waiting work is planned in queue order, and backfill must not postpone earlier reservations. When an earlier eligible reservation is blocked by an unknown release, later reservations cannot take the cards it may require. Existing ready night offers convert using their original allocation time. A predicted end past 09:00 is permitted with a warning. Passing an estimate or deadline never stops a workload.

When the planner can estimate a queued night reservation, the table shows its predicted node and cards, marked as an estimate. Replanning, earlier releases, overdue work and priority changes can change this prediction; only the allocation shown after the reservation starts is definitive. If the release time or allocation cannot be predicted, the table shows a fixed-node or dual-node requirement as specified and pending; automatic single-node requests remain pending without a guessed node.

The card grid distinguishes reservation records from observed NPU processes. It shows whether a reserved card has processes attributed to its owner or a registered shared user, other people, both, or no detected process; it also shows processes on cards without a reservation. A stale or unavailable inventory, unknown process card, unknown ownership, or conflicting reservations yields an appropriate unverified state. A missing NPU process does not prove that a container or host is empty. Forecasts describe booking gaps and do not override observed use.

Only the owner may add or remove up to 32 employee IDs on their own queued, ready or active reservation. Adding uses a name or employee-ID search whose results must agree on both node rosters; the server checks again at submission. A roster failure or mismatch prevents addition. These users are recognized on the active reservation's allocated node and cards only; a process with unknown cards remains unverified. Shared continuing use after the 09:00 normal reset is limited to the previously allocated cards and container runs that began before the reset. The allowance ends when the reservation is cancelled or finished. The separate personnel whitelist and container guard policies are unchanged.

Apart from the process-independent night-to-night handoff, before 09:00 active night reservations finish automatically after at least three distinct fresh, complete process inventories over at least 20 seconds show no NPU process on any allocated card. Any process on an allocated card, unknown card IDs, stale or incomplete node inventory resets the empty period. To avoid finishing before an agent starts, automatic finish before the scheduled end requires that a process attributed to the owner or an allowed user was previously observed on the allocation; the observation is persisted. If no such process was observed, automatic finish cannot occur before the predicted end. This checks NPU occupancy, not the lifetime of the service or its CPU processes, and never stops workloads. At and after the night boundary active carryovers require manual finish. When process monitoring is disabled, the UI retains manual finish as a fallback.

Each resource offer has a persisted ten-minute claim window, capped by any earlier scheduling deadline. The server scheduler runs independently of open browsers. After ten minutes unclaimed, the offer releases its allocation and moves behind the first later queued reservation in the same task type and urgency class that depends on its cards, skipping unrelated requests. Jointly expired offers are compared against a released baseline to detect shared dependencies. An unknown active release may be hypothetically released only to identify the beneficiary; real allocation still waits for actual release. Keep the original position when the affected reservation is already earlier or no later beneficiary exists. A short request may still receive another offer as non-delaying backfill after moving. The original application timestamp remains. A new offer gets a fresh offer ID; claim requests must carry the displayed ID, rejecting stale clicks after reallocation. Restarting the proxy must not reset an existing offer's timer or queue order, and already active work is never postponed.

While the homepage remains open, send desktop reminders on allocation and each minute during the claim window, deduplicated within that offer. Show the remaining claim time and timeout count in the table. **Start use** acts directly on one click; cancellation and finishing retain confirmation dialogs. Verify the exact ten-minute boundary, one-position movement, restart persistence, simultaneous timeouts, stale claims, reminder cadence and the absence of a start-confirmation dialog.

Successful desktop-notification verification is saved in the current browser for the signed-in account and reused after page reload or service updates while permission remains granted. If no saved verification exists but permission has already been granted, the page automatically sends one test notification and saves the result after it is shown. A revoked permission or delivery error clears the saved verification. Accounts are isolated; restricted browser storage may prevent persistence. This does not prove that operating-system notification settings remain enabled indefinitely.

The dashboard refresh menu offers 1, 5, 10 and 30 seconds, defaulting to 1 second. Configure Grafana's minimum dashboard refresh interval to 1 second. The embedded queue follows the selected refresh interval and pauses its polling when the dashboard is set to Off; user actions can still refresh it immediately. This controls page polling, not the exporters' collection or Prometheus scrape cadence.

Set `task_queue.daily_reset: true` to clear normal reservation records, including active records, at 09:00 in the configured timezone. Unstarted reservations from the elapsed night are cancelled; active night reservations retain their original start, duration and allocation and become manually finishable morning carryovers. Accounts, sessions and running workloads remain intact. Previously registered normal-task people/nodes are remembered for informational classification of container instances started before reset. A first-time enablement starts the schedule at the next 09:00, while an existing scheduler catches up after downtime. The UI defaults to zero hours and thirty minutes.

For deployments using strict nights and normal priority, the optional `task_queue.night_carryover_cutoff_hour` accepts hours with minute precision (for example, `9.5` for 09:30 in the configured timezone). It releases the registration at the cutoff without stopping the container; omission leaves the previous behavior unchanged. The optional integer `task_queue.missed_claim_limit` cancels a reservation after that many offers each remain unclaimed for ten minutes; `0` or omission disables this policy. Manually moving a reservation back does not increment the count, and an offer released before the ten-minute threshold for another scheduling boundary does not count. Set this per cluster rather than implicitly applying an A5 policy to A3.

The optional integer `task_queue.normal_reservation_limit` limits each account's unfinished normal reservations, counting queued, ready and active records. It accepts 1–5 and defaults to 5; A5 uses 3. Night reservations do not consume this normal quota, while the existing combined limit of five unfinished reservations remains. Lowering the limit does not cancel existing records; it blocks new normal submissions until the account is below the limit.

The new-reservation form's avoid-window toolbar includes an **以此为默认** button that saves the signed-in account's selection immediately, without submitting a reservation. When editing the avoid windows of a queued or ready normal reservation, its owner may also select **以此为默认** before saving; that reservation and the account's default slots are then updated in one transaction. Defaults persist in `unified_user_preferences` across sessions, browsers, restarts and daily reservation cleanup. Empty defaults mean no avoided slots. A normal enqueue that omits `avoid_slots` uses the account default; an explicit list overrides it for that reservation. The state API publishes only the current account's `default_avoid_slots`. Other existing reservations remain as submitted. Editing another person's reservation as an administrator cannot change either person's defaults.

Private mobile notifications, confirmed release/defer operations, and optional group notices are a separate [messaging hub integration](../assets/welink-hub/README.md). They are disabled unless the operator configures the local authenticated endpoints, hub, platform access, and recipients.

Owners may move their queued or ready reservations down one position within the same task type. Verified administrators can reorder queued reservations. Neither operation preempts active work. Active reservations appear first in the table without changing queue order. A task is a bottleneck when releasing it immediately enables a waiter or its projected end determines a due waiter's estimated start. For overdue tasks, compare hypothetical releases to identify both individual dependencies and tasks jointly blocking a waiter; other active and offered allocations remain in the simulation. Do not claim that releasing one task makes a waiter start immediately when other allocations still block it. Non-bottleneck overtime allowances are estimates and may be unavailable; overdue tasks affecting a waiter do not display a speculative allowance. Normal bottlenecks receive advance reminders at 10 and 5 minutes where the duration permits. Overdue blockers are reminded every 5 minutes, other overdue owners every 15 minutes. After five minutes, notify only the nearest directly affected waiter, including simultaneous independent waiters where applicable. Notifications depend on the open, signed-in browser and permissions. These calculations do not guarantee that workloads have stopped.

Set `task_queue.monitor_processes: true` for read-only registration checks from local Prometheus. Optional `prometheus_url` defaults to `http://127.0.0.1:9090` and must remain loopback; `process_metric_prefix` must match the process collector. The proxy emits `*_queue_process_registration`, joined to process rows by node and process lifetime key using `patch_dashboard.add_registration_status`. Known named processes without a matching active registration are marked as unregistered/suspected queue jumping. Desktop alerts are sent only to the named account itself and owners of ready/active reservations overlapping the process's node and NPU cards; invalid card IDs do not produce targeted alerts. Unknown, inconsistent or stale inventory is marked for verification, not attributed to a guessed person. The feature does not stop containers; teams may have coordinated use outside the queue.

## Concurrent logins to multiple deployments

Personal queue sessions use a cookie name scoped to a persisted random database
namespace and the request's host/port. This lets A5 and A3 SSH tunnels share
`127.0.0.1` without replacing each other's login cookie. Cookies themselves are
not isolated by TCP port; the different names prevent accidental collisions,
not attacks by an untrusted service sharing the same browser host.

The namespace is created once in `queue_meta` and survives proxy restarts and
normal database backups. Account IDs, existing sessions and reservations remain
unchanged. New logins write only the scoped cookie. A valid old
`a5_queue_session` is adopted into the local scope after a successful API
request, without deleting or rewriting that shared cookie; an unupgraded
deployment can therefore coexist. Tokens issued by another database are never
adopted. A scoped cookie, including an invalid one, takes precedence over the
legacy cookie.

Logout revokes only the selected token and leaves a scoped logged-out marker
for seven days, preventing fallback to an older valid legacy login. It never
deletes another deployment's cookie. If an old login was already overwritten,
sign in once again after upgrade. Refresh existing tabs; the Windows tunnel
launcher and employee ID/name do not need to change. This scopes personal queue
sessions; Grafana administrator authentication remains managed separately.

## Card capacity and A3 migration

`task_queue.cards_per_node` in the central proxy configuration defaults to `8`.
Omitting it preserves A5's IDs 0–7, single-node sizes 1–8, dual-node totals
2/4/8/16, two groups of four, and the original allocation ordering. Existing
A5 payloads without the new capacity field remain valid. Both configured nodes
must have the same supported capacity, either 8 or 16.

For A3 deployments exposing logical NPU IDs 0–15, set `cards_per_node: 16`.
Single-node requests allow 1–16, dual-node totals allow 2/4/8/16/32, and
half-node groups contain eight cards. The homepage renders 16 tiles per node.
Process occupancy, shared-use card matching and night completion use the same
0–15 IDs. Omit `npu_card_map` for direct logical IDs, or use a per-node identity
map. An existing paired map such as `"15": 7` must be removed or changed to
identity when switching to logical16. Invalid card IDs and stale inventories
remain unverified and cannot establish that a night reservation is empty.

The state API exposes `cards_per_node`. The updated UI includes it in enqueue
requests. In 16-card mode a missing or mismatched value returns HTTP 409 with
a refresh instruction, preventing an old eight-slot browser from silently
submitting a different resource request. Refresh existing tabs after upgrade.

Capacity is recorded in SQLite. Changing an existing database's capacity does
not automatically resize or release reservations. A mismatch refuses startup;
normal A5 upgrades preserve allocations, claim windows and active work.

Only an old **A3 paired-eight layout**, where slot x represented logical IDs
2x and 2x+1, can use the following opt-in migration. Do not run it on A5.
Stop the central queue proxy and take a consistent SQLite backup first; keep
workloads and collectors running. Deploy the new runtime and configure 16-card
capacity with direct logical IDs, then run on the stopped queue database:

```sh
python assets/runtime/queue_a3_migration.py \
  --database /path/on/data-volume/queue.db \
  --nodes node-a node-b --from-layout a3-paired8
```

The transaction doubles each old per-node requested count and expands each
allocation and shared continuing grant, preserving original physical coverage.
It keeps account/session records, task IDs, timestamps, durations, claim/offer
fields and priorities. A migration marker makes repeats a no-op; invalid old
allocations roll back the transaction. The explicit source-layout argument is
mandatory. Restart only the queue proxy, verify capacity 16 and the preserved
allocations, and check both nodes' process-source freshness. Do not restore an
old database after new reservations have been accepted without reconciling them.

## Legacy per-node reservations and Stop

The remaining sections describe the older per-node workflow, not unified mode. Reuse the existing [control proxy and mutual-TLS host agents](container-control.md). The default deployment wizard remains read-only. This legacy implementation reserves whole nodes in FIFO order and does not allocate individual cards. Its confirmed Stop/finish behavior must not be applied to the current unified queue.

## Establish the ownership model

Confirm whether startup is manual or automated, and the unit of reservation, when unknown. This implementation supports manual startup and one active reservation per node. Do not deploy it as an automatic executable-job scheduler.

Users register an employee ID, display name and personal password, then join either node's queue directly. No administrator approval or preassigned container is required. Registration, start and end records work without a container. Names and optional container associations are self-declared; passwords protect account/task access but do not independently verify corporate identity or container ownership. Do not describe this model as verified container ownership. Enable employee-based association only when requested and the team uses a consistent employee-ID convention. This reuses monitored attribution clues, not shell-history inference or independent corporate authentication.

Without automatic matching, an active reservation may optionally be associated with a running container after the user explicitly confirms it is their own. This associates existing and later NPU processes of that container instance. Do not use a shared multi-user container. The association cannot be changed, and a container cannot belong to two unfinished reservations on the same node. A user with host SSH/root access can still start jobs outside the queue; the webpage cannot enforce exclusive hardware use against them. Personal registration does not modify the trusted process-name roster or bypass the automatic container guard.

## Automatic association by employee ID

For deployments that request it, set `task_queue.auto_match_employee: true` on the proxy and every host agent. Also set the host agent's `task_queue.process_url` to its existing process-exporter metrics URL and `task_queue.process_metric_prefix` to the matching prefix (for example `ascend_process_`). Install `queue_ownership.py` on hosts and `queue_auto.py` on the proxy, with the updated queue modules. The ownership reader uses the existing `container_guard.py` helpers even if automatic guarding is disabled; install that dependency without enabling the guard policy.

After **开始使用**, the active node reservation continuously matches current NPU containers to the account's stored employee ID. The page displays matched containers and removes the manual-binding action. A person with multiple matching containers controls all listed targets through the reservation. Stop shows each container and PID, then rechecks the exact target set on confirmation. Changes require a new confirmation. The host rechecks employee attribution before accepting and executing a personal Stop. Real administrator direct Stop retains its override.

Require a successful, complete process inventory no more than 30 seconds old, container metadata no more than 45 seconds old, live process identities, exact Docker membership, unchanged container start time and the same employee on every current NPU process in each target. Unknown, mixed or unverifiable ownership blocks the affected target; an explicit conflict blocks personal Stop until resolved. Unavailable inventory blocks the operation rather than treating it as empty. Matching never starts or stops a workload by itself. Containers without NPU jobs are not auto-associated.

All matched targets are listed before multi-container Stop. Track each host operation durably, leave cancellation pending until all outcomes are known, and retain the reservation if any target fails or matching work remains. Never retry signals blindly. With zero matches, ending/cancelling only completes the record; with remaining NPU work, **结束登记** offers process/container stopping and waits for verified success before releasing the slot. Registration remains self-declared and does not change the trusted name roster, guard or whitelist.

## Installation on an existing control deployment

Keep actual host paths in the workspace-required operator directory on the existing data volume. Preserve config, certificates, guard state, roster and administrator credentials. Back up changed files with neutral timestamped names. No new port is needed.

1. Install the updated `container_agent.py` and `queue_processes.py` on every host. The latter uses the existing `control_common.py` and `process_exporter.py` modules. Verify Linux `os.pidfd_open`, `signal.pidfd_send_signal`, `/proc` visibility, current Docker/NPU access and Python 3.9+.
2. Add `"task_queue":{"operations_dir":"/data/operator/monitor/data/task-queue-operations"}` to each agent's existing JSON. Create that directory mode `0700`, owned by the agent user. Add only that directory to the service's `ReadWritePaths` if `ProtectSystem=strict` is in use. Keep the mTLS listener and Docker permissions unchanged.
3. Install updated `control_proxy.py` plus `queue_http.py`, `queue_store.py`, `queue_ui.py`, `queue_metrics.py`, `queue_auto.py` and `queue_processes.py` on the central host, readable by its dedicated unprivileged service user. Retain existing runtime dependencies. Add `"task_queue":{"database":"/data/operator/monitor/data/task-queue/queue.db","metric_prefix":"ascend","timezone":"UTC"}` to the proxy JSON. Choose a valid IANA display timezone (for example `Asia/Shanghai`) for the deployment. Create the DB parent mode `0700`, owned by the proxy user; allow this parent in `ReadWritePaths` for SQLite's WAL sidecars. Keep `UMask=0077`. The proxy must not gain Docker socket access.
4. Apply `patch_dashboard.add_queue_panels(dashboard, node_names, prefix)` for homepage queue tables, or `add_queue_link()` for a link only. Homepage tables are inserted after the guard table, preserving existing panels. Add one Prometheus scrape job targeting the existing proxy's loopback port, `metrics_path: /a5-queue/metrics`, `scrape_interval: 5s`; validate with `promtool check config` before reloading Prometheus. The endpoint publishes only public queue fields, and an empty row per idle node. Verify the new target in addition to existing targets. Preserve data-source IDs, metric prefixes, titles, Stop links and guard links. Existing `/a5-control/confirm` links redirect to `/a5-queue/control`; keep `targetBlank:true` so Grafana's client router does not swallow the route.
5. Reload systemd only if its configuration changed, then restart changed services. Do not restart workloads, clear queue data or reset passwords. When upgrading the earlier grant-based queue, update the proxy's three queue modules and restart only the proxy. The database migrates its uniqueness index to permit multiple reservations without containers; legacy grant records are no longer consulted. Preserve existing users, sessions and reservations and take a consistent SQLite backup first. Check service health, the two separate queue sections, the dashboard link, anonymous viewing, real administrator identity, and every existing scrape target.
6. Generate the Windows access package as the final workflow step. Existing launchers continue to use the same proxy port; users need no new client dependency. Optional HTTPS and the local tunnel access the same server-side accounts and reservations, but browsers have separate sessions on different origins.

## User workflow

1. Open the dashboard's **任务排队 / 我的任务** link. Register an employee ID, name and personal password (10–128 characters), or sign in from any PC.
2. Enter a task description and **预计占用（小时）** in the desired server's queue section and select **加入队列**. Each server has a separate queue and start/end records. No personal password is preset. The requested duration is displayed for coordination only; expiry never automatically stops a task.
3. When first and the node has no active reservation, select **开始使用** and confirm. Launch the service yourself over SSH. This button only records occupancy; no container is required.
4. After finishing, select **结束登记**. In automatic mode it checks the current matching NPU jobs; in manual mode it checks the associated container, if any. The confirmation dialog offers **仅停止 NPU 进程** or **停止整个容器** when there are matched targets. It lists every affected target and warns that whole-container stopping interrupts all its services. After confirmation, retain occupancy until every stop succeeds and no matching work remains; then mark the task **已结束** and release the slot. Failure, remaining processes or an unknown result retains occupancy. With no matched target, end the record without sending a stop command. A bound container without NPU work can still be explicitly closed in manual-association mode.
5. For browser Stop in automatic mode, review the matched containers on the active task; no binding step is needed. In manual mode, first select **关联容器（可选）** and confirm your own container. **Stop** offers **仅停止 NPU 进程** (TERM, then KILL for remaining selected processes after five seconds) or **停止整个容器** (Docker stop with 30-second grace). The latter affects all container processes, including non-NPU services. Cancelling a waiting reservation never signals anything.
6. Only the submitting account or a real administrator can change a task, manually associate its container (when enabled) or stop its confirmed targets. Administrators can also use the dashboard Stop link directly. Personal users can follow that same link for their own associated active reservation. The guard/whitelist page still requires a real Grafana administrator.

Homepage tables show queue position, status, employee ID/name, task, application time, requested duration, actual start time and elapsed use. The associated container is shown on the task page. Elapsed use starts at **开始使用**, remains zero while waiting, and is computed from server time. Finished tasks leave the current homepage queue; the owner's recent history (and administrator history) keeps fixed start/end times and elapsed duration in the task page. Existing reservations without requested duration show a blank duration instead of an invented value.

## Security and failure behavior

Personal passwords use random salts and scrypt hashes in the private SQLite database. Session tokens are random, hashed in the database, HttpOnly and SameSite=Strict; HTTPS cookies are Secure. Do not ship databases, server key files, personal details or local passwords in packages. Password/name forms and API bodies must never enter logs.

Every mutation checks same origin and a custom header, and destructive confirmation tokens expire after 60 seconds and are consumed once. Ownership comes from the stored session account and reservation; administrator authority comes from Grafana. Client-supplied node names are restricted to the configured hosts. No browser-supplied command, hostname or Docker API path is executed.

The host compares full container ID, container start time, current NPU exporter membership, Docker membership and PID start ticks against the confirmation. Process mode opens PID handles and rechecks identity before any signal, avoiding numeric PID reuse. It does not kill non-NPU parent/supervisor processes, so an external launcher can respawn workers. In that case the reservation stays active and reports remaining processes; it does not repeatedly kill unconfirmed workers. A restarted container instance is not substituted for the original target.

Both modes record the actor, mode, target, selected PIDs and result without passwords or commands. Finishing with stop and cancellation both stay pending until the host's durable operation record confirms the result. After a service interruption, reconcile status without automatically repeating signals. Unknown results retain the reservation; review state before retrying. Persist the intended terminal state (`completed` for finishing, `cancelled` for cancellation) so recovery keeps the right outcome. An additive database migration gives legacy pending cancellations their original outcome. Finish-stop must be explicitly requested (`stop: true`) in both preview and confirmation, bound to the same one-use token and selected mode; old finish requests never gain implicit stop permission. Protect and back up the SQLite database and operation records with their containing directories.

## Validation

The A5 unified form includes a required `purpose` (预约事项), stored as a trimmed single line of at most 120 characters. Every new reservation, including API and agent requests, must include a nonblank purpose; missing, null or whitespace-only values are rejected before insertion. Existing rows without a purpose remain readable and editable. The form input has room for approximately 15 Chinese characters; this display width does not change the 120-character content limit. The list renders the purpose as text. `POST /a5-queue/api/unified-resources` accepts `job`, `offer_id`, `confirmed: true` and changed `machine`/`cards`/`cards_per_node`, `requested_seconds`, or `purpose`. Owners and administrators can edit queued/ready reservations before night takeover; active reservations cannot be edited. Edits retain the ID, creation time, queue order, shared users and avoid slots. A changed ready offer gets a new token without restarting the claim deadline; night edits revalidate conflicts transactionally and retain fixed cards for duration-only changes.

For A5-118/124, `task_queue.require_personnel_whitelist: true` validates personal logins against both nodes' existing personnel rosters, including the registered name. A missing entry denies login and booking; an unavailable roster fails closed with a clear message. Existing sessions are rechecked against live rosters for booking, editing, claiming and extending (including Agent endpoints). State reports `reservation_allowed` and `reservation_block_reason` for the page; its brief status cache never authorizes writes. Reading and releasing existing reservations remain available.

If a legacy account was registered under an incorrect name, signing in with its employee ID and the exact name confirmed by both live rosters corrects only the account's name. Its account ID, existing credentials, reservations, sessions and personal defaults are retained. The server supplies the verified name internally after a fresh successful whitelist check; request fields cannot authorize a rename. Wrong names, missing or inconsistent roster entries, unavailable rosters, and deployments without whitelist enforcement never enable this correction.

Run `test_queue*.py` (including automatic matching and multi-target HTTP tests) alongside the existing suite. The HTTP tests need aiohttp and fake both Grafana and host agents; they cover self-service registration without containers, independent node queues, optional association, migration, cross-account denial, forged roles, FIFO/occupancy, one-use confirmation, stale PIDs, CSRF, both Stop modes, finish-stop confirmation, pending/failed occupancy, recovery of completion state, and the old link redirect. The Linux PID-handle test signals only its own disposable CPU subprocess and verifies another subprocess survives. Do not test with business containers.

In a real browser verify: anonymous view, registration/login status, separate node queues, start/end records, automatic matching or optional manual association as configured, the actual dashboard link, and the Stop modal's two choices. Use intercepted fixture API responses for frontend task mutations, or an isolated test backend. Preview a real target if needed but do not confirm a production stop for testing. Do not confuse a skipped local aiohttp test with an executed HTTP test; use the server's isolated staging directory if it has the required dependency.


## Optional agent reservation API

This opt-in API uses the existing self-declared employee ID/name login, not independent identity authentication. Only enable it when that trust model is acceptable and server-side allocation reminders are configured for all intended users. Install `queue_agent.py`, `queue_mobile.py` and the updated `queue_http.py` on the queue proxy, and set `task_queue.agent_reservations_enabled: true` for the intended A5 deployment. The normal web-only desktop notification check is unchanged; agent bookings rely on the separately operated server reminder channel. A message platform accepting a notification does not prove delivery.

After the existing same-origin login, `POST /a5-queue/api/agent-enqueue` accepts `{operation, request}`. `operation` is a random lowercase 32-hex identifier. `request` must contain `purpose` and may contain `machine`, `cards`, `requested_seconds`, `night`, `not_before`, `avoid_slots` and `backfill_min_seconds`; the existing scheduler validates all queue rules. The receipt and reservation commit in one SQLite transaction. Reuse the original operation and identical request after an uncertain response, or use `POST /a5-queue/api/agent-result` with `{operation}`; neither endpoint returns another account's receipt. A reused operation with different content or account is rejected. Query the normal state endpoint for current queue information. See `skills/npu-reservation/SKILL.md` for the portable client and interaction workflow.

For A5 and both A3 queues, an opted-in short backfill may end at an earlier reservation's predicted start without the ten-minute buffer when the earlier reservation is held until that time by an avoid window and the selected cards could have accommodated it earlier without that window. If the start is determined by resource availability or another overlapping reservation requires a buffer, the buffer remains. The offer persists its no-buffer classification across replans and restarts. An overdue backfill still blocks the earlier reservation until normal release handling; ending registration does not stop a workload.

Use a local SSH tunnel or certificate-verified HTTPS for user-facing access. Do not expose the unencrypted loopback proxy publicly or place personal identities and local endpoint configuration in the repository. Test with temporary databases and a fake backend; do not create real reservations merely to exercise the API.


### Optional A5 scheduling controls

Set these keys under `task_queue` for the unified queue. Leave site addresses, certificates and deployment-specific windows outside the repository.

- `normal_enqueue_daytime_only` limits new regular bookings to 09:00–24:00 in the configured queue timezone. Existing queued jobs are retained overnight.
- `agent_morning_booking_block` blocks new agent bookings from 09:00 until 10:00. Existing receipts, claims and other actions remain available.
- `morning_web_captcha` requires a short-lived image challenge during the morning window. Install the Cairo shared library on the proxy host and deploy the matching web UI. A missing renderer prevents challenge issuance. Reload older browser tabs after upgrading.
- `node_unavailability` describes recurring node lending windows. Configure the corresponding guard schedule and timezone on each node as described in the [handoff](../../../docs/a5-agent-handoff.zh.md).
- Set `automatic_night_process_stop` to false to disable automatic process stops by the night coordinator. Reservation expiry does not establish that a workload has exited.

The queue distinguishes predicted allocations from assigned cards. Whole-node allocations use the configured card count per node. Use the current offer and actual allocations when claiming or starting a workload.
