# 屏签 · 公共阅览厅电子墨水馆签词版值班交接

上游提供电子墨水终端的馆签实体和候选检索词，下游采用通过影子路由门禁的馆签检索词发布。

命中错误巷道、终端水位停滞或词版撤回后回退到已授权实体巷道索引。在线计算依据为关键词重叠与首位误召对照，终端版次及心跳硬门禁。

## 模块和业务规则

- 电子墨水控制点。馆签控制点保存像素限制、分馆和心跳水位；暂停状态与标签发布联动。
- 馆签文字与物理架。馆签所属展示点和巷道码唯一，快速换架使旧签不再被关键词查询返回。
- 候选检索词。候选词片归属固定馆签，保留多语同义词优先级和停用状态；线上词片独立于影子枚举。
- 现场词影子回放。测试对照用期望馆签和候选片版本，聚合未命中与首位误召回以后控制终端发布。
- 馆签发布与线上兜底。发布固定词版本与终端版本，在线只返回已发布且健康的关键词命中；离线显示实体巷道索引。

## 使用演示记录走完整班次

1. `live-shadow-gate`（operator）提交 `{"node": "bay-a", "fragment": "map-202"}`。响应状态 200，核对 `{"passed": true}`。
2. `publish-term`（admin）提交 `{"release": "release-1", "node": "bay-a", "fragment": "map-202", "epoch": 1, "label_version": 1, "fragment_version": 2}`。响应状态 200，核对 `{"release": "release-1"}`。
3. `terminal-search`（viewer）提交 `{"node": "bay-a", "term": "magnified", "language": "en", "at": 105}`。响应状态 200，核对 `{"mode": "keyword"}`。
4. `retire-term`（admin）提交 `{"fragment": "map-202", "revision": 2}`。响应状态 200，核对 `{"version": 3}`。
5. `terminal-search`（viewer）提交 `{"node": "bay-a", "term": "magnified", "language": "en", "at": 110}`。响应状态 200，核对 `{"mode": "aisle_map", "reason": "term_unpublished"}`。
