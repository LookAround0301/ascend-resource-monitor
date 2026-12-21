"""Exercise the CLI and real HTTP/SSE paths on four temporary loopback fixtures."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, os, sys, tempfile, threading, subprocess, time
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from datetime import datetime, timezone, timedelta

skill = Path(__file__).resolve().parents[1] / "skills/npu-reservation"
sys.path.insert(0, str(skill / "scripts"))
import client, desktop
from pools import POOLS

job = "a" * 32
fixtures = {
    "a5": ("A5-111", "A5-116"),
    "a3-101": ("node-101", "node-103"),
    "a3-139": ("node-25-139", "node-25-140"),
    "k31": tuple("A5-" + str(n) for n in (179, 183, 187, 191, 220, 224, 228, 232)),
}
prefixes = ["A5", "A3_101103", "A3_139140", "EIGHT_NODE"]


class API(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def handle_request(self):
        op = self.path.split("/")[-1]
        data = json.loads(
            self.rfile.read(int(self.headers.get("Content-length", 0))) or b"{}"
        )
        self.server.trace.append((op, data))
        self.send_response(200)
        if op == "agent-stream":
            self.send_header("Content-type", "text/event-stream")
            self.end_headers()
            if self.server.delay:
                time.sleep(0.6)
            for i, s in enumerate(["ready", "active", "due", "ended"], 1):
                if i <= data["after"]:
                    continue
                row = {"job": job, "seq": i, "state": s, "occurred": 1}
                self.wfile.write(
                    ("id: " + str(i) + "\ndata: " + json.dumps(row) + "\n\n").encode()
                )
                self.wfile.flush()
                if i == 2 and self.server.drop:
                    return
            return
        self.send_header("Content-Type", "application/json")
        if op == "login":
            self.send_header("Set-Cookie", "auth=fixture; Path=/")
        self.end_headers()
        response = {
            "ok": True,
            "job": job,
            "recorded": True,
            "name": "Test",
            "operation": data.get("operation"),
        }
        if op == "state":
            response = {
                "nodes": self.server.nodes,
                "tasks": [
                    {"mine": True, "id": job},
                    {"collaborator": True, "id": "b" * 32},
                    {"mine": False, "id": "c" * 32},
                ]
                if self.headers.get("Cookie")
                else [],
                "server_time": 123,
            }
        self.wfile.write(json.dumps(response).encode())


def check(pool, *args, rc=0, extra=None):
    global count
    completed = subprocess.run(
        [
            sys.executable,
            "-B",
            str(skill / "scripts/reservation.py"),
            "--pool",
            pool,
            *args,
        ],
        cwd=base,
        env={**env, **(extra or {})},
        capture_output=True,
        text=True,
        encoding="utf8",
        timeout=16,
    )
    assert completed.returncode == rc and "Traceback" not in completed.stderr, (
        pool,
        args,
        completed.returncode,
        completed.stdout,
        completed.stderr,
    )
    count += 1
    return [json.loads(l) for l in completed.stdout.splitlines() if l]


count = 0
with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
    base = Path(td)
    servers = {}
    urls = {}
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("A3_", "A5_", "EIGHT_NODE_", "CODEX_", "PYTHON"))
    }
    env.update(USERPROFILE=td, HOME=td, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    for key, prefix in zip(fixtures, prefixes):
        api = ThreadingHTTPServer(("127.0.0.1", 0), API)
        servers[key] = api
        api.trace = []
        api.nodes = fixtures[key]
        api.drop = False
        api.delay = False
        stack.callback(api.server_close)
        stack.callback(api.shutdown)
        threading.Thread(target=api.serve_forever, daemon=True).start()
        urls[key] = "http://127.0.0.1:" + str(api.server_port)
        env[prefix + "_RESERVATION_HOME"] = str(base / key)
        check(
            key,
            "configure",
            "--employee",
            "a12345678",
            "--name",
            "Test",
            "--url",
            urls[key],
        )
    assert len(list(base.glob("*/config.json"))) == 4
    out = check("all", "query")[0]
    assert out["ok"] and list(out["pools"]) == list(fixtures)
    for key, result in out["pools"].items():
        assert result["nodes"] == list(fixtures[key]) and [
            t["id"] for t in result["tasks"]
        ] == [job, "b" * 32]
    assert list(check("a3", "query")[0]["pools"]) == ["a3-101", "a3-139"]
    assert check("140", "query")[0]["pool"] == "a3-139"
    assert check("A5-179", "query")[0]["pool"] == "k31"
    partial = check(
        "all",
        "query",
        rc=2,
        extra={
            "A3_139140_RESERVATION_HOME": str(base / "missing"),
            "A3_101103_QUEUE_URL": urls["a5"],
        },
    )[0]["pools"]
    assert (
        partial["a3-139"]["status"] == "unconfigured"
        and partial["a3-101"]["status"] == "error"
        and partial["k31"]["ok"]
    )
    for k in ["all", "a3", "111"]:
        check(k, "action", "finish", "--job", job, rc=2)
    for k in ["118", "124", "node-25-101"]:
        check(k, "query", rc=1)
    check("a5", "create", "--cards", "1", "--minutes", "30", rc=2)
    check("a5", "create", "--purpose", "  ", "--cards", "1", "--minutes", "30", rc=1)
    check(
        "a3-101", "create", "--machine", "140", "--cards", "2", "--minutes", "30", rc=1
    )
    check(
        "k31",
        "create",
        "--nodes",
        "179",
        "179",
        "--cards",
        "2",
        "--minutes",
        "30",
        rc=1,
    )
    check(
        "k31",
        "create",
        "--nodes",
        "179",
        "187",
        "--machine",
        "auto",
        "--cards",
        "4",
        "--minutes",
        "120",
        rc=2,
    )
    check(
        "k31",
        "create",
        "--nodes",
        "179",
        "187",
        "--cards",
        "3",
        "--minutes",
        "120",
        rc=1,
    )
    check(
        "k31",
        "create",
        "--machine",
        "multi:8",
        "--cards",
        "24",
        "--minutes",
        "120",
        rc=1,
    )
    invalid = base / "bad"
    invalid.mkdir()
    (invalid / "config.json").write_text(
        json.dumps(dict(url=123, name="Test", employee="a12345678"))
    )
    mixed = check(
        "all", "query", extra={"A3_101103_RESERVATION_HOME": str(invalid)}, rc=2
    )[0]["pools"]
    assert (
        mixed["a3-101"]["status"] == "error"
        and sum(r["ok"] for r in mixed.values()) == 3
    )
    check("a3-101", "query", extra={"A3_101103_RESERVATION_HOME": str(invalid)}, rc=1)
    with (
        patch.dict(os.environ, env, clear=True),
        patch.object(client, "datetime") as fake_time,
    ):
        fake_time.now.return_value.hour = 9
        for spec in ([], ["--night-start", "2027-01-01 02:00"]):
            try:
                client.run(
                    POOLS["a5"],
                    [
                        "create",
                        "--purpose",
                        "Test",
                        "--cards",
                        "1",
                        "--minutes",
                        "60",
                        *spec,
                    ],
                )
            except ValueError as exc:
                assert "09:00" in str(exc)
            else:
                raise AssertionError("A5 09:00 restriction")
    for key, prefix in zip(fixtures, prefixes):
        with patch.dict(os.environ, env, clear=True):
            del os.environ[prefix + "_RESERVATION_HOME"]
            root = POOLS[key].root()
            assert root == base / POOLS[key].directory
            if key.startswith("a3-"):
                os.environ["A3_RESERVATION_HOME"] = str(base / key)
                assert client.settings(POOLS[key])["url"] == urls[key]
                assert POOLS[key].root(aggregate=True) == root
    assert not any(
        op not in ("state", "login") for api in servers.values() for op, _ in api.trace
    )
    print(
        "PASS routing, partial queries, identity filtering and wrong queue rejection",
        flush=True,
    )
    for key, prefix in zip(fixtures, prefixes):
        api = servers[key]
        api.trace.clear()
        alt = servers["a3-139" if key != "a3-139" else "k31"]
        n = len(alt.trace)
        check(
            key,
            "action",
            "finish",
            "--job",
            job,
            extra={prefix + "_QUEUE_URL": urls["a3-139" if key != "a3-139" else "k31"]},
            rc=1,
        )
        assert alt.trace[n:] == [("state", {})]
        params = {
            "a5": ["--machine", "111", "--purpose", "模拟任务"],
            "a3-101": ["--machine", "103"],
            "a3-139": ["--machine", "140"],
            "k31": ["--nodes", "179", "187", "--avoid-slots", "25", "24", "25"],
        }[key]
        if not (key == "a5" and datetime.now(timezone(timedelta(hours=8))).hour == 9):
            op = check(key, "create", "--cards", "2", "--minutes", "60", *params)[0][
                "operation"
            ]
            check(key, "recover", op)
            f = base / key / "requests" / (op + ".json")
            j = json.loads(f.read_text("utf8"))
            assert j.pop("pool") == key
            f.write_text(json.dumps(j), "utf8")
            check(key, "retry", op)
            writes = [data for o, data in api.trace if o == "agent-enqueue"]
            assert len(writes) == 2 and writes[0] == writes[1]
            payload = writes[0]["request"]
            if key == "k31":
                assert payload["selected_nodes"] == ["A5-179", "A5-187"] and payload[
                    "avoid_slots"
                ] == [24, 25]
            else:
                assert payload["machine"] == fixtures[key][0 if key == "a5" else 1]
            assert ("purpose" in payload) == (key == "a5")
        check(key, "action", "claim", "--job", job, "--offer-id", "test")
        check(key, "action", "extend", "--job", job, "--minutes", "20")
        a = check(key, "action", "finish", "--job", job)[0]["operation"]
        check(key, "action-retry", a)
        writes = [d for o, d in api.trace if o == "agent-action"]
        assert [w["action"] for w in writes] == [
            "claim",
            "extend",
            "finish",
            "finish",
        ] and writes[-1] == writes[-2]
        check(key, "shared", "list", "--job", job)
        check(key, "shared", "search", "--job", job, "--query", "Test")
        check(
            key,
            "shared",
            "add",
            "--job",
            job,
            "--employee",
            "a11111111",
            "--name",
            "Test",
        )
        check(key, "shared", "remove", "--job", job, "--employee", "a11111111")
        check(key, "events", "--job", job, "--after", "1")
        print(
            "PASS " + key + " request journals, recovery, actions and shared users",
            flush=True,
        )
    script = base / "adapter.py"
    script.write_text(
        """import json,sys
from pathlib import Path
e=json.load(sys.stdin)
with Path(sys.argv[1]).open('a') as f:print(json.dumps(e),file=f)
print(json.dumps({'accepted':True,'event_id':e['event_id']}))
""",
        "utf8",
    )
    adapter = base / "adapter.json"
    logfile = base / "events.log"
    adapter.write_text(json.dumps([sys.executable, str(script), str(logfile)]), "utf8")
    for key, api in servers.items():
        api.drop = key == "a3-101"
        api.delay = key == "a3-139"
        args = ["push", "--job", job, "--session", "fixture", "--adapter", str(adapter)]
        if api.delay:
            args += ["--background"]
        out = check(key, *args)
        if api.delay:
            assert out[0]["connected"]
            for i in range(80):
                if any(
                    json.loads(f.read_text())["state"] == "ended"
                    for f in (base / key / "push").glob("*/status.json")
                ):
                    break
                time.sleep(0.1)
            else:
                raise AssertionError("background child failed")
        assert [d["after"] for o, d in api.trace if o == "agent-stream"] == (
            [0, 2] if api.drop else [0]
        )
        assert len([1 for o, d in api.trace if o == "agent-bound"]) == 1
        f = next((base / key / "push").glob("*/cursor.json"))
        assert json.loads(f.read_text())["after"] == 4
        rows = [
            json.loads(l)
            for l in logfile.read_text().splitlines()
            if json.loads(l)["pool"] == key
        ]
        assert [r["event_id"] for r in rows] == [
            job + ":" + str(i) for i in range(1, 5)
        ]
    print(
        "PASS 4 streams, isolated cursors, reconnect, background child and acknowledgement",
        flush=True,
    )
    from io import StringIO
    import contextlib

    class RPC:
        calls = []

        def initialize(self):
            pass

        def close(self):
            pass

        def call(self, name, params):
            self.calls.append(params["arguments"]["prompt"])
            return {
                "content": [
                    {"type": "text", "text": json.dumps({"threadId": "fixture"})}
                ]
            }

    plan = base / "plan.txt"
    plan.write_text("fixture")
    with (
        patch.dict(os.environ, {**env, "CODEX_THREAD_ID": "fixture"}, clear=True),
        patch.object(desktop, "Rpc", RPC),
    ):
        for key in POOLS:
            for _ in range(2):
                payload = dict(
                    job=job,
                    pool=key,
                    session="fixture",
                    event_id=job + ":1",
                    state="ready",
                    plan=str(plan),
                )
                with (
                    patch.object(sys, "argv", ["desktop.py", key]),
                    patch.object(sys, "stdin", StringIO(json.dumps(payload))),
                    contextlib.redirect_stdout(StringIO()) as out,
                ):
                    desktop.main()
                    assert json.loads(out.getvalue())["accepted"]
        assert len(RPC.calls) == 4 and all(
            "--pool " + k in msg for k, msg in zip(POOLS, RPC.calls)
        )
    print(
        "PASS desktop routing and durable deduplication under mock RPC;",
        count,
        "CLI checks",
    )
