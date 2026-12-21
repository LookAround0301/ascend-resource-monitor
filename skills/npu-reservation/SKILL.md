---
name: npu-reservation
description: 统一查询和管理昇腾 NPU 卡预约，覆盖 A5 111/116、A3 101/103 和 139/140、K3.1 八机池。用于查排队、普通或夜间约卡、领取、续期、结束、共同使用人及经授权的到号推送和 Agent 执行。仅部署模型或查询机器性能时不自动约卡。
---

# NPU 统一预约

使用 Python 3 运行本目录的 `scripts/reservation.py --pool 队列 命令`。在已安装 uv 的 Windows 上可用 PowerShell `& (uv python find) "$HOME\.codex\skills\npu-reservation\scripts\reservation.py" --pool all query`。根据指定节点选择队列，以下表为准。表中为当前适配的站点标识，部署在其他站点时先核对并调整 scripts/pools.py 中的节点清单和对应规则。

| 队列 | 节点 | 创建时选择机器 |
|---|---|---|
| a5 | 111、116 | `--machine 111` 或 A5-116，必须提供 `--purpose "实际事项"` |
| a3-101 | 101、103 | `--machine 101` 或 node-103 |
| a3-139 | 139、140 | `--machine 139` 或 node-25-140 |
| k31 | 179、183、187、191、220、224、228、232 | `--nodes 179 187` 或自动分配 |

K3.1 机器在接口中也叫 A5-xxx。不要把 118/124、其他机器或仅提到 Kimi 模型的请求自动映射到某个池。两个 A3 队列各自调度，跨队列预约分别提交且无法保证同时成功或开始。所有记录都带上队列和预约编号。写操作仅用于用户已经明确要求的队列和操作，若信息不足先查明或只澄清缺失项。

## 查询和预约

- 看全部用 `--pool all query`，看两组 A3 用 `--pool a3 query`。逐队列报告本人及共同使用的预约、状态、分配、排队位置和服务端可用的预计时间。部分失败时返回码 2，读取 JSON 的 pools，保留成功结果并明确不可用的队列。机器占用数据过期或归属不明时不可据此判空闲。查询最快可用资源时明确预测的不确定性。
- 单队列用 `--pool a3-139 query` 等。确认节点、服务器时间及队列限制，A3 的 agent_reservations_enabled 缺失不代表禁用。首次使用、隧道或配置问题读 [连接与配置](references/site.md)。不用其他池的地址或身份替代。
- 新建前读 [分池规则](references/rules.md)。命令为 `--pool 队列 create --cards 总卡数 --minutes 分钟` 加机器选择、事项及相应选项。单机自动、双机分别用 `--machine auto`、`--machine dual`。夜间加 `--night-start "YYYY-MM-DD HH:MM"`，默认北京时间。仅用户允许短时插空才用 `--backfill-minutes N`。明确授权且参数齐全即可提交，无需小鲁班私聊确认。预约成功或绑定成功会触发小鲁班提示，不能保证设备送达。
- 返回队列、预约编号、实际状态、卡位或位置。ready 提醒及时领取。预约与实际进程独立，未经委托不启动或停止业务。发生未知结果时，原队列用 `recover 请求编号`，即使 404 也可能仍在处理。只用 `retry 原请求编号` 重发原请求。领取、续期、结束结果不明仅用 `action-retry 原操作编号` 核实，禁止新建重复操作。
- 共同使用人命令在单队列前缀后接 `shared list --job 编号`、`shared search --job 编号 --query 姓名或工号`、`shared add --job 编号 --employee 工号` 或 `shared remove --job 编号 --employee 工号`。仅申请人可管理，重名先澄清，添加可带 `--name 姓名` 核验。结果不明先查名单。

## 领取、续期、结束和推送

处理这些动作或绑定自动执行前，读 [执行与推送](references/agent-loop.md) 和对应的 [分池规则](references/rules.md)。区分单次动作和持续授权，不从一次预约推断后续委托。已明确的选择直接沿用。等待依赖服务器推送，不定时查询预约、用 SSH 检查预约进度或扫描回执。按队列及事件编号去重，未验证原会话唤醒能力前不承诺无人值守。Windows 后台 SSH/SCP 使用无窗口方式。
