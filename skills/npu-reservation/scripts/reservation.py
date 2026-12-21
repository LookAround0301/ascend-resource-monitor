"""Single entry point. Multi-queue dispatch is deliberately read-only."""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from urllib.error import URLError

import client
from pools import POOLS, resolve


def query(pool):
    try:
        conn = client.Client(pool, client.settings(pool, aggregate=True))
        conn.login()
        return {"ok": True, **conn.state()}
    except client.Unconfigured as exc:
        return {"ok": False, "status": "unconfigured", "error": str(exc)}
    except (
        HTTPException,
        client.ApiError,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        URLError,
    ) as exc:
        return {"ok": False, "status": "error", "error": str(exc)}


def main():
    parser = argparse.ArgumentParser(
        description="NPU 统一预约。--pool 放在命令前，all 和 a3 仅允许 query。",
        epilog="例：reservation.py --pool a3-139 create --help",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--pool",
        required=True,
        help="a5 / a3-101 / a3-139 / k31 / a3 / all 或仅查询时使用节点号",
    )
    parser.add_argument(
        "command",
        choices=(
            "configure",
            "query",
            "create",
            "shared",
            "recover",
            "retry",
            "events",
            "action",
            "action-retry",
            "push",
        ),
    )
    parser.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.pool in ("all", "a3"):
        if args.command != "query" or args.args:
            parser.error("多个队列仅允许无附加参数的 query，其他操作请指定唯一队列")
        pools = [p for p in POOLS.values() if args.pool == "all" or p.a3]
        with ThreadPoolExecutor(max_workers=len(pools)) as executor:
            results = dict(zip([p.key for p in pools], executor.map(query, pools)))
        ok = all(item["ok"] for item in results.values())
        print(json.dumps({"ok": ok, "pools": results}, ensure_ascii=False))
        return 0 if ok else 2

    pool = resolve(args.pool)
    if args.pool != pool.key and args.command != "query":
        parser.error(
            "操作请使用队列名 " + pool.key + "，指定机器用 --machine 或 --nodes"
        )
    if args.command == "push":
        import push

        push.run(pool, args.args)
    else:
        client.run(pool, [args.command, *args.args])
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (
        HTTPException,
        client.ApiError,
        ValueError,
        RuntimeError,
        TypeError,
        OSError,
        URLError,
    ) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
