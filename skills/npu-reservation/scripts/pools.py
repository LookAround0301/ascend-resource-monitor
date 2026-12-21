"""Queue identity, local data roots and machine selection."""

import os
from dataclasses import dataclass
from pathlib import Path


class PoolMismatch(ValueError):
    """The service at this address belongs to a different queue."""


@dataclass(frozen=True)
class Pool:
    key: str
    label: str
    prefix: str
    directory: str
    nodes: tuple
    default_url: str = ""

    @property
    def a3(self):
        return self.prefix == "A3"

    @property
    def employee_pattern(self):
        if self.a3:
            return r"(?:[a-z][0-9]{8}|[a-z]wx[0-9]{7}|p_[a-z][a-z0-9_]{0,31})"
        return r"[a-z][0-9]{8}"

    def env(self, suffix, aggregate=False):
        if self.a3:
            specific = os.getenv("A3_" + self.directory.split("/")[-1] + "_" + suffix)
            if specific:
                return specific
            if aggregate and suffix in ("RESERVATION_HOME", "QUEUE_URL", "CA_FILE"):
                return None
        return os.getenv(self.prefix + "_" + suffix)

    def root(self, aggregate=False):
        return (
            Path(
                self.env("RESERVATION_HOME", aggregate) or Path.home() / self.directory
            )
            .expanduser()
            .resolve()
        )

    def validate(self, state):
        nodes = state.get("nodes") if isinstance(state, dict) else None
        if (
            not isinstance(nodes, list)
            or len(nodes) != len(self.nodes)
            or not all(isinstance(n, str) for n in nodes)
            or set(nodes) != set(self.nodes)
        ):
            raise PoolMismatch(
                "节点与所选队列 " + self.key + " 不匹配，已停止。请核对入口和资源池。"
            )

    def machine(self, name):
        if (
            name in ("auto", "dual")
            or self.key == "k31"
            and name in ("multi:4", "multi:8")
        ):
            return name
        if self.key != "k31":
            for node in self.nodes:
                if name in (node, node.rsplit("-", 1)[1]):
                    return node
        raise ValueError(
            "机器不属于所选队列或分配方式不支持；K3.1 指定节点请使用 --nodes"
        )

    def prepare(self, args):
        """Normalize only the resource-specific portion of an enqueue request."""
        result = {"machine": self.machine(args.machine)}
        if self.key == "a5":
            if not args.purpose.strip() or len(args.purpose) > 120:
                raise ValueError("请提供 1–120 字的真实预约事项")
            result["purpose"] = args.purpose
        if self.key == "k31":
            if not args.night_start and args.minutes > 480:
                raise ValueError("普通任务最长 8 小时")
            if args.nodes:
                nodes = ["A5-" + n if n.isdigit() else n for n in args.nodes]
                if len(set(nodes)) != len(nodes) or not set(nodes) <= set(self.nodes):
                    raise ValueError("指定机器无效或重复")
                result.update(machine="selected", selected_nodes=nodes)
            count = (
                len(args.nodes)
                if args.nodes
                else {"auto": 1, "dual": 2, "multi:4": 4, "multi:8": 8}[args.machine]
            )
            if args.cards % count or args.cards // count not in (1, 2, 4, 8):
                raise ValueError("K3.1 总卡数须均分到各机器，每台 1、2、4 或 8 卡")
            if args.avoid_slots is not None:
                if any(slot < 0 or slot > 47 for slot in args.avoid_slots):
                    raise ValueError("避开时段编号须在 0–47 内")
                result["avoid_slots"] = sorted(set(args.avoid_slots))
        return result


POOLS = {
    p.key: p
    for p in (
        Pool(
            "a5",
            "A5 111/116",
            "A5",
            ".a5-reservation",
            ("A5-111", "A5-116"),
            "http://127.0.0.1:13000",
        ),
        Pool(
            "a3-101",
            "A3 101/103",
            "A3",
            ".a3-reservation/101103",
            ("node-101", "node-103"),
        ),
        Pool(
            "a3-139",
            "A3 139/140",
            "A3",
            ".a3-reservation/139140",
            ("node-25-139", "node-25-140"),
        ),
        Pool(
            "k31",
            "K3.1 八机",
            "EIGHT_NODE",
            ".eight-node-reservation",
            tuple(
                "A5-" + n
                for n in ["179", "183", "187", "191", "220", "224", "228", "232"]
            ),
            "http://127.0.0.1:13179",
        ),
    )
}


def resolve(name):
    for pool in POOLS.values():
        if name == pool.key or any(
            name in (node, node.split("-")[-1]) for node in pool.nodes
        ):
            return pool
    raise ValueError("请明确队列 a5、a3-101、a3-139 或 k31，或给出受支持的节点号。")
