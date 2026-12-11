# 屏签 · 公共阅览厅电子墨水馆签词版值班交接

上游提供电子墨水终端的馆签实体和候选检索词，下游采用通过影子路由门禁的馆签检索词发布。

命中错误巷道、终端水位停滞或词版撤回后回退到已授权实体巷道索引。在线计算依据为关键词重叠与首位误召对照，终端版次及心跳硬门禁。

## 模块和业务规则

- 电子墨水控制点。馆签控制点保存像素限制、分馆和心跳水位；暂停状态与标签发布联动。
- 馆签文字与物理架。馆签所属展示点和巷道码唯一，快速换架使旧签不再被关键词查询返回。
- 候选检索词。候选词片归属固定馆签，保留多语同义词优先级和停用状态；线上词片独立于影子枚举。
- 现场词影子回放。测试对照用期望馆签和候选片版本，聚合未命中与首位误召回以后控制终端发布。
- 开馆前问法核验单。两张备选问法卡（含用途）确定性派一张，同一句问法的大小写变体只算一种；派出的问法在现场回放指对架才放行发布，晚到的错架记录拦下发版并把缘由留在原单。
- 馆签发布与线上兜底。发布固定词版本与终端版本，在线只返回已发布且健康的关键词命中；离线显示实体巷道索引。

## 使用演示记录走完整班次

1. `live-shadow-gate`（operator）提交 `{"node": "bay-a", "fragment": "map-202"}`。响应状态 200，核对 `{"passed": true}`。
2. `publish-term`（admin）提交 `{"release": "release-1", "node": "bay-a", "fragment": "map-202", "epoch": 1, "label_version": 1, "fragment_version": 2}`。响应状态 200，核对 `{"release": "release-1"}`。
3. `terminal-search`（viewer）提交 `{"node": "bay-a", "term": "magnified", "language": "en", "at": 105}`。响应状态 200，核对 `{"mode": "keyword"}`。
4. `retire-term`（admin）提交 `{"fragment": "map-202", "revision": 2}`。响应状态 200，核对 `{"version": 3}`。
5. `terminal-search`（viewer）提交 `{"node": "bay-a", "term": "magnified", "language": "en", "at": 110}`。响应状态 200，核对 `{"mode": "aisle_map", "reason": "term_unpublished"}`。

## 开馆前问法核验

同一句问法无论怎样换大小写，本版只算一种问法：现场回放按归一化键 `query_key` 聚合，`phrase-variants` 返回每种问法的回放份数与不同拼写数。

1. `open-verification`（operator）提交两张备选卡和用途，例如 `phrase_a="magnified print"`、`phrase_b="magnified atlas"`，都指向同一大字本架 `target`。系统按核验单号确定性地派其中一张；两名馆员同时提交同一单号只建一张单、领同一句问法，接班馆员用 `verification-dispatch` 回查派的是哪句。
2. 派出的问法先在现场词回放里登记（`shadow-search`），`verification-gate` 按当前节点/词片/馆签版本重新核算：必须有命中、无错架或空召回、在线首选仍是目标架。
3. `publish-term`（admin）携带 `verification` 发版。发版前若收到一条晚到的错架记录，门禁不通过，发版停下；原单 `verification-record` 仍显示当时派的问法、`state="blocked"` 和 `block_reason`。发布成功后原单转为 `released` 并记下发布号。
4. 512 份大小写各异的回放预读一次后，连续查核验单 100 次的第 95 百分位耗时不超过 8 毫秒，回放表上的 `idx_shadow_gate` 覆盖索引支撑该热查。
