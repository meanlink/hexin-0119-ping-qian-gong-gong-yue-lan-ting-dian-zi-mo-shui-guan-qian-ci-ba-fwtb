# 屏签 · 公共阅览厅电子墨水馆签词版

电子墨水终端的馆签实体和候选检索词经在线校验后生成通过影子路由门禁的馆签检索词发布。主要处理命中错误巷道、终端水位停滞或词版撤回后回退到已授权实体巷道索引。

## 启动和演示

```sh
python3 -m app demo
python3 -m app seed
python3 -m app commands --role operator
python3 -m app call live-shadow-gate --role operator --body '{"node":"bay-a","fragment":"map-202"}'
python3 -m unittest -q
```

Docker 启动使用 `docker compose up -d --build --wait`。Gateway 监听 `http://127.0.0.1:19828`，可用 `GET /health` 探测。`SERVICE_PORT` 可覆盖端口，`SERVICE_DATABASE` 可覆盖本地 SQLite 路径。`./data/service.sqlite3` 为默认本地文件。结束时运行 `docker compose down`；仅需清除本地状态时追加 `-v`。

HTTP 先 `POST /session` 取得短期令牌，然后将 JSON 发送给 `POST /commands/<命令>`。角色和本地演示口令对应 `admin/admin-demo`、`operator/operator-demo`、`viewer/viewer-demo`。详细 HTTP 协议见 [接口说明](docs/http.md)，通用配置见 [.env.example](.env.example)。

## 业务操作

- 三角色均可用 `node-record`、`branch-nodes`、`visible-widths`、`node-cadence`、`display-sizes`、`label-record`、`aisle-labels`、`exact-aisle`、`title-prefix`、`fragment-record`、`label-phrases`、`term-collisions`、`approved-ranking`、`branch-keywords`、`shadow-record`、`probe-history`、`extra-misses`、`multilingual-shadow`、`release-record`、`release-history`、`term-versions`、`terminal-search`、`verification-record`、`verification-dispatch`、`phrase-variants`。
- 操作员和管理员可用 `branch-sizes`、`heartbeat-node`、`install-label`、`operator-folio`、`labels-removed`、`layout-gaps`、`record-fragment`、`pending-terms`、`bounded-terms`、`shadow-search`、`false-first`、`top-expected`、`live-shadow-gate`、`installed-branch-terms`、`current-panel-publishers`、`open-verification`、`verification-gate`。
- 管理员专用 `claim-node`、`suspended-nodes`、`suspend-node`、`archive-label`、`approve-term`、`retire-term`、`outdated-run`、`publish-term`、`node-rollback-alerts`。

[值班交接](docs/shift.md)列出工作流、业务规则和故障分支。实例数据放在 `fixtures/day.json`，业务处理位于 `domain/`，`runtime/` 提供本地 HTTP、授权、审计与 SQLite WAL，`tests/` 包含回归测试。

## 运行环境

使用 Python 3.11.2 标准库及 SQLite WAL。Compose 启动 API、Gateway、Worker、存储健康检查和审计五个服务，共用名为 `state` 的持久化卷。自带 `unittest` 测试套件，也可用环境已有的 `pytest -q` 执行。许可见 [MIT LICENSE](LICENSE)。
