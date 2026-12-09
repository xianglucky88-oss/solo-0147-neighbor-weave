# Neighbor Weave 规格

输入是定维向量和标签。`Index` 保存版本快照，近邻查询按距离次数预算遍历多层图，同时按访问条件筛选候选。撤回点可继续连通路径，压实随后移除撤回点。

## 模块职责

源码位于 `neighborweave/`，生产入口由 `neighborweave/__init__.py` 导出。

| 模块组 | 职责 | 文件名 |
| --- | --- | --- |
| `topology` | 构建多层邻接、评估邻边多样性和串接底层轨道 | `channels`, `diversity`, `draft`, `heights`, `insert`, `layering`, `ring`, `settings`, `vertex` |
| `retrieval` | 按硬距离次数预算遍历图并过滤结果 | `descent`, `filtering`, `frontier`, `hits`, `item`, `metric`, `query`, `scorebook`, `search` |
| `reference` | 穷举邻居并生成召回和预算诊断 | `budget_curve`, `compare`, `coverage`, `exact`, `inspection` |
| `catalog` | 原子提交、压实与快照差异 | `change`, `change_report`, `index`, `rebuild`, `snapshot` |
| `archive` | 快照编码及载入结构验证 | `__init__`, `exporting`, `importing`, `invariants`, `persistence` |

## 运行契约

- **撤回节点仍可供路径探索**。从 `Index / search` 进入。在 11、42、130 次距离预算下过滤召回分别为 0、0.5、1，竞争提交仅一个成功。有限预算允许只返回部分候选。
- **逐版本核对向量检索**。从 `Index / exhaustive` 进入。24 次查询在充分预算时与穷举相同，较小预算的距离调用不超额。读取按指定不可变快照执行。
- **快照签名有效时验证图结构**。从 `load / Index` 进入。摘要有效的非法邻接仍拒绝，原快照身份保持。格式与拓扑验证通过后才接受快照。
- **备用节点分段接管**。从 `SegmentRestore / Index.restore` 进入。现有导出文件按任意字节边界切片接收，缓冲超出内存上限即落盘，不在内存中保留整份快照。任一恢复路径的重导出字节与完整恢复一致，原查询预算下近邻结果相同；快照未收齐、摘要不符或图结构非法时拒绝发布，线上查询继续走旧索引。

## 范围

实现使用平方欧氏距离与确定性分层；较小预算只给近似结果。过滤作用于返回集合，索引仍可访问撤回点与标签不匹配的点。提交和压实涉及复制图快照。快照摘要用于数据完整性检查，应用权限由调用方管理。

支持 Linux 上的 Python 3.11.2。示例使用固定输入并检查结果，便于跨架构重复执行。
