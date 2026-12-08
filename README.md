# Neighbor Weave

带过滤与版本快照的近似向量索引。输入是定维向量和标签。`Index` 保存版本快照，近邻查询按距离次数预算遍历多层图，同时按访问条件筛选候选。撤回点可继续连通路径，压实随后移除撤回点。

## 在 Linux 上运行

依赖 Python 3.11.2 的标准库。在仓库根目录编译并运行第一个示例。

```sh
python3 -m compileall -q neighborweave examples
python3 -B -m examples.retired_bridge
```

也可构建容器。构建时会核对 Python 版本并编译源码，容器的默认命令会运行同一个示例。

```sh
docker build -t neighborweave .
docker run --rm --network none neighborweave
```

| 场景 | 命令 | 核对结果 |
| --- | --- | --- |
| 撤回节点仍可供路径探索 | `python3 -B -m examples.retired_bridge` | 在 11、42、130 次距离预算下过滤召回分别为 0、0.5、1，竞争提交仅一个成功 |
| 逐版本核对向量检索 | `python3 -B -m examples.catalog_consistency model` | 24 次查询在充分预算时与穷举相同，较小预算的距离调用不超额 |
| 快照签名有效时验证图结构 | `python3 -B -m examples.catalog_consistency corruption` | 摘要有效的非法邻接仍拒绝，原快照身份保持 |

[生产模块和维护边界](PROJECT_SPEC.md)
