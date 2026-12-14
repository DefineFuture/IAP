# IAP——智能接入协议（草案）

[English](README.md) · 项目页面：<https://capalens.com/zh/iap/>

> **状态：草案 `0.1-draft`。** IAP 是 CapaLens 项目提出的早期提案，**不是**任何标准组织采纳的标准，
> 也**不是** MCP 的组成部分，内容都可能修改。不存在“IAP 认证”或“符合 IAP 标准”这样的东西，
> 任何产品都不应这样描述自己。

AI 系统通过 MCP 服务器、API、智能体和技能连接外部世界，我们把这些统称为**智能接入**（IA）。接入之前，
通常要有人检查它：工具有没有说明，定义和实际提供的是否一致，哪些地方没有检查到。现在每个检查工具
各用各的格式记录结果，结果无法从一个工具带到另一个工具，读的人也无法判断这份结果说的还是不是眼前
这个接入。

IAP 是记录这些结果的一套数据语言。它规定：

- **证据记录**：检查了什么、谁检查的、用的哪套规则、什么时候、看到了什么，以及**没有覆盖**什么；
- 怎样把记录**绑定**到当时读到的定义原文（对 RFC 8785 规范化 JSON 计算 SHA-256）；
- 怎样给记录**签名**（DSSE 信封中的 in-toto 声明，Ed25519），以及怎样验证；
- 怎样**发布和查找**记录（约定位置上的索引文件）；
- 使用方怎样判断证据**是否还能用**（八种证据状态）；
- 检查方怎样把**规则集公开成数据**（检查项目录），被检查方怎样**回应**。

IAP 有意**不定义分数、等级、信任级别和总体结论**。一条记录是某个检查方在某个时刻观察到的证据，不是
对被检查对象的保证，怎么决定由使用证据的人自己负责。

## 仓库内容

| 路径 | 内容 |
| --- | --- |
| [`specs/`](specs/) | 规范：总纲 `IAP.md`、`IA-1`、`IAP-0` 至 `IAP-7`。暂以中文为准，英文译本在 [`specs/en/`](specs/en/)。 |
| [`schemas/`](schemas/) | 九份结构文件（JSON Schema 2020-12）：记录、声明、信封、密钥、索引、使用方要求、评估、目录、回应。 |
| [`registries/`](registries/) | 形态代码表，以及动作、结果、方法、证据状态等词表。 |
| [`examples/`](examples/) | 5 条有效记录、31 条无效记录、一份目录，以及示例中被计算摘要的定义原文。全部为虚构。 |
| [`conformance/`](conformance/) | 测试向量（清单共 105 个条目）：规范化、信封、索引、目录、回应、评估。 |
| [`src/iap/`](src/iap/) | 参考实现：Python 库和 `iap` 命令行，覆盖 IAP-4 的七个角色。 |
| [`tests/`](tests/) | 参考实现的测试，直接运行本仓库的向量。 |
| [`tools/`](tools/) | 示例和向量的生成脚本，以及仓库自检。 |

建议从总纲读起：[`specs/IAP.md`](specs/IAP.md)。

## 参考实现

需要 Python 3.11 或更高版本。软件包尚未发布到 PyPI，请从仓库安装：

```bash
pip install -e ".[sign]"
```

`sign` 附加项会安装 `cryptography` 包，生成密钥和签名需要它；校验、验证、读取索引和评估不需要。

### 命令行

```bash
# 这个文件是不是有效的记录、目录或回应
iap validate examples/valid/mcp-full.json

# 一条记录里有什么（按结果计数，不给分数）
iap inspect examples/valid/mcp-full.json

# 按 IAP-1 第 5.2 节计算一份定义的摘要
iap digest examples/definitions/query_inventory.json

# 生成签名密钥，给记录签名，用你接受的密钥验证信封
# （示例记录完成于 2026-11-20，密钥必须在那时已经启用，否则验证按规则 V6 拒绝）
iap keygen --out my-signing-key.json --not-before 2026-11-01T00:00:00Z --json > my-public-key.json
iap sign examples/valid/mcp-full.json --key my-signing-key.json -o record.iap.dsse.json
iap verify record.iap.dsse.json --keys my-public-key.json

# 给一个目录里的记录生成索引；检查索引以及它列出的每个文件
iap index build ./records --publisher "Example Checker Team"
iap index check ./records/iap-index.json

# 按你自己的要求得出证据状态（没有总体结论）
iap evaluate record.iap.dsse.json --requirements my-requirements.json \
    --keys my-public-key.json --definition query_inventory=./now/query_inventory.json

# 检查一份目录，并检查一条记录是否按目录使用规则集
iap catalogue check examples/catalogue/example-rules-2026.11.json --record examples/valid/mcp-full.json

# 用 IAP-4 的测试向量检验本实现
iap conformance
```

每条命令都可以加 `--json` 得到机器可读的输出。退出码：`0` 文件符合规范的要求；`1` 违反了某条规则，
或证据未通过验证；`2` 命令无法执行。

`iap keygen` 写出的私钥文件是秘密，不要放进版本库。密钥怎样保管由签名方自己负责，不在协议范围之内。

### 作为库使用

```python
import json
from iap import check_record, verify, evaluate

record = json.load(open("examples/valid/mcp-full.json", encoding="utf-8"))
for problem in check_record(record):      # 空列表表示有效
    print(problem.rule, problem.message)  # 例如 "S1"、"schema"

result = verify(envelope, accepted_keys)  # 接受哪把密钥由你决定
if result.verified:
    evaluation = evaluate(result.record, my_requirements, now="2026-12-01T00:00:00Z",
                          current=digests_i_computed_now, verified=True)
    print(evaluation["status"])           # 八种状态之一，没有结论
```

| 角色（IAP-4） | 模块 | 规范 |
| --- | --- | --- |
| 产出方 | `iap.produce` | IAP-1 |
| 校验方 | `iap.record` | IAP-1 |
| 签名方 | `iap.envelope`、`iap.keys` | IAP-2 |
| 验证方 | `iap.envelope` | IAP-2 |
| 索引读取方 | `iap.index` | IAP-3 |
| 评估方 | `iap.evaluate` | IAP-5 |
| 目录读取方 | `iap.catalogue`、`iap.response` | IAP-6、IAP-7 |

### 这个实现做什么，不做什么

- 它通过了 IAP-4 `0.1-draft` 测试向量中全部七个角色的全部向量（套件摘要
  `5b704f3894721eb101fc5a8e97ed7d42e9e9d554377e61ed3b5410916c1a0be4`）。这是我们按 IAP-4 第 6 节允许的
  写法对一个工具所作的自我陈述，不是认证。
- 它**不检查**任何接入。其中没有检查器，也没有规则集：它读、写、签名、验证和评估别的检查器产出的记录。
- 通过 HTTPS 读取索引时遵守 IAP-3 第 7 节的限制（只用 HTTPS、不带凭据、限制大小、页数、重定向和时间、
  不访问内部地址）。这条路径的策略有单元测试覆盖，但**没有**对真实发布的索引运行过，因为目前还没有
  这样的索引。
- 索引之间的指针只报告，不跟随。
- `conformance/dsse/keys.json` 中的测试密钥连种子一起公开。工具默认拒绝它们，只有加上
  `--allow-test-keys` 或 `--test-seed` 才使用；它们不得用于任何真实签名。
- 纯 Python 的 Ed25519 代码只用于测试向量和验证。用真实密钥签名一律通过 `cryptography` 包。
- 这是针对草案规范的早期软件，没有经过独立的安全审查。

## 开发

```bash
pip install -e ".[dev]"
ruff check src tests
mypy
pytest
python tools/check.py        # 仓库自检：结构文件、示例、向量、套件摘要
iap conformance
```

修改示例或向量时，改生成脚本（`tools/make_examples.py`、`tools/make_vectors.py`）后重新生成，不要手改
生成出来的文件。

## 参与和反馈

这是公开征求意见的草案。现阶段最有用的是指出错误、提出异议、报告含糊之处。见
[CONTRIBUTING.md](CONTRIBUTING.md)；可能属于安全漏洞的问题见 [SECURITY.md](SECURITY.md)。规范怎样修改见
[`specs/IAP-0.md`](specs/IAP-0.md)，其中第 8 节列出尚未决定的事项。

## 许可

- 代码、结构文件、登记表、示例、测试向量和工具：[Apache License 2.0](LICENSE)。
- `specs/` 下的规范正文和图：知识共享署名 4.0 国际许可协议（CC BY 4.0），见
  [LICENSE-docs.md](LICENSE-docs.md)。

就规范作出的专利承诺见 `specs/IAP-0.md` 第 7 节，其文字尚未经律师确认。

版权所有 2026 南京定义未来科技有限公司（Nanjing Define Future Technology Co., Ltd.）
