# Neighbor Weave 规格

输入是定维向量和标签。`Index` 保存版本快照，近邻查询按距离次数预算遍历多层图，同时按访问条件筛选候选。撤回点可继续连通路径，压实随后移除撤回点。

## 模块职责

源码位于 `neighborweave/`，生产入口由 `neighborweave/__init__.py` 导出。

| 模块组 | 职责 | 文件名 |
| --- | --- | --- |
| `topology` | 构建多层邻接、评估邻边多样性和串接底层轨道 | `channels`, `diversity`, `draft`, `heights`, `insert`, `layering`, `ring`, `settings`, `vertex` |
| `retrieval` | 按硬距离次数预算遍历图并过滤结果；分片目录只交回本地排名 | `descent`, `filtering`, `frontier`, `hits`, `item`, `metric`, `query`, `scorebook`, `search`, `shard` |
| `reference` | 穷举邻居并生成召回和预算诊断；合并分片排名并算出间隔损失与权重梯度 | `budget_curve`, `compare`, `coverage`, `exact`, `inspection`, `margin`, `training` |
| `catalog` | 原子提交、压实与快照差异 | `change`, `change_report`, `index`, `rebuild`, `snapshot` |
| `archive` | 快照编码及载入结构验证 | `__init__`, `exporting`, `importing`, `invariants`, `persistence` |

## 运行契约

- **撤回节点仍可供路径探索**。从 `Index / search` 进入。在 11、42、130 次距离预算下过滤召回分别为 0、0.5、1，竞争提交仅一个成功。有限预算允许只返回部分候选。
- **逐版本核对向量检索**。从 `Index / exhaustive` 进入。24 次查询在充分预算时与穷举相同，较小预算的距离调用不超额。读取按指定不可变快照执行。
- **快照签名有效时验证图结构**。从 `load / Index` 进入。摘要有效的非法邻接仍拒绝，原快照身份保持。格式与拓扑验证通过后才接受快照。
- **分片目录训练检索距离**。从 `Shard / batch_loss` 进入。距离是各坐标平方差的加权和；每条查询取可见同类中最远者为正例、范围内最近异类为负例，单条间隔损失为训练间隔减去两者距离差，有效配对等权计入整批，梯度按实际选中配对计算。不同分片布局与送达顺序下结果与同版完整目录一致。

## 范围

实现使用平方欧氏距离与确定性分层；较小预算只给近似结果。过滤作用于返回集合，索引仍可访问撤回点与标签不匹配的点。提交和压实涉及复制图快照。快照摘要用于数据完整性检查，应用权限由调用方管理。

支持 Linux 上的 Python 3.11.2。示例使用固定输入并检查结果，便于跨架构重复执行。
