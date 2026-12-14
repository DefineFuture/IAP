# IAP-1 智能接入协议：证据记录数据模型

| | |
| --- | --- |
| 版本 | 0.1-draft（第一版公开草案） |
| 日期 | 2026-11-30 |
| 编辑 | 南京定义未来科技有限公司（Nanjing Define Future Technology Co., Ltd.） |
| 许可 | 正文 CC BY 4.0；登记表与结构文件 Apache-2.0 |
| 结构文件 | `schemas/evidence-record.schema.json`（JSON Schema 2020-12） |

## 本文状态

本文是**第一版公开草案**，2026 年 12 月 15 日公开征求意见。IAP 由 CapaLens 项目提出，不是任何标准组织采纳的标准，也不是 MCP 的组成部分。不存在“IAP 认证”或“符合 IAP 标准”这样的状态。成熟度阶段和修改流程见 IAP-0。

## 摘要

本文规定一条**证据记录**的结构：一次检查针对哪个对象的哪个版本，由谁、用什么方法、在什么时间做的，观察到了什么，没有看什么。

本文不规定签名封装（IAP-2）、发现与传输（IAP-3）、使用方怎样处理记录（IAP-5）、检查项目录（IAP-6）和回应与披露（IAP-7）。本文不规定任何调用方式，也不规定任何评分方法。整套规范的原则见总纲（IAP）。

## 1. 一致性约定

本文中的“必须”“不得”“应当”“不应”“可以”，分别对应 RFC 2119 和 RFC 8174 中的 MUST、MUST NOT、SHOULD、SHOULD NOT、MAY，仅在以粗体出现时具有规范性含义。

第 3 至 9 节是规范性内容。示例和第 10 节之后的内容是说明性内容。

结构文件与本文不一致时，以结构文件为准，并视为本文的缺陷。

## 2. 术语

本文使用 IA-1 的术语。另外：

| 术语 | 含义 |
| --- | --- |
| 证据记录 | 一次检查的完整记录，下文简称“记录” |
| 检查方 | 做检查并出具记录的一方 |
| 使用方 | 读取记录并自行作出决定的人或程序 |
| 检查项 | 对照某条要求的一项检查，由 `checkId` 标识 |
| 检查结果 | 一个检查项针对一个对象得到的结果 |
| 条件 | 使用方关心的一项要求，其状态由检查结果支撑 |
| 补充声明 | 发布者关于接入的陈述，现有描述格式没有承载它 |

## 3. 记录

### 3.1 格式

记录是一个 JSON 对象，采用 UTF-8 编码。它**必须**通过结构文件的校验，并满足第 8 节的语义规则。

### 3.2 成员

| 成员 | 是否必需 | 内容 |
| --- | --- | --- |
| `iapVersion` | 必需 | 本文版本，当前为 `"0.1-draft"` |
| `recordId` | 必需 | 记录标识，形如 `urn:uuid:…` 的 UUID |
| `language` | 可选 | 记录中文字所用的语言，BCP 47 标签，如 `zh-CN`、`en` |
| `subject` | 必需 | 被检查的对象，见第 4 节 |
| `checker` | 必需 | 检查方及其工具和规则版本，见第 4.1 节 |
| `scope` | 必需 | 检查范围，见第 6.4 节 |
| `time` | 必需 | 检查的起止时间和可选的有效期 |
| `findings` | 必需 | 检查结果，至少一项，见第 6 节 |
| `conditions` | 可选 | 条件，见第 7.1 节 |
| `declarations` | 可选 | 补充声明，见第 7.2 节 |
| `relations` | 可选 | 与其他记录的关系，见第 7.3 节 |
| `attestations` | 可选 | 外部证明引用，见第 7.4 节 |
| `extensions` | 可选 | 扩展，见第 9 节 |

记录**不得**包含上表以外的顶层成员。

### 3.3 不设分数和等级

记录**不得**包含任何把多项检查结果合并成单一结论的成员，包括分数、等级、评级、星级、徽章、“可信”或“已认证”标记。这类内容也**不得**放进 `extensions`。

使用方**可以**按自己的策略对检查结果作出判断；该判断不是记录的一部分，**不得**以本规范的名义表述。

## 4. 主体与检查方

`subject` 说明被检查的是谁。

| 成员 | 是否必需 | 内容 |
| --- | --- | --- |
| `ref` | 必需 | IA-1 第 7.2 节的引用对象 |
| `form` | 必需 | IA-1 第 4 节的形态代码 |
| `name` | 可选 | 便于阅读的名称 |
| `version` | 必需 | 被检查的版本，或版本未知的原因 |
| `publisher` | 可选 | 发布者名称，以及是否官方发布：`yes`、`no`、`unknown` |
| `definitions` | 必需 | 所读定义的摘要，见第 5 节 |
| `definitionsUnreadReason` | 视情况 | 一份定义也没读到时，写明原因，见第 5.4 节 |

`version` **必须**是下面两种之一：

- `{"value": "…"}`：对象自己报告的版本；
- `{"unknownReason": "…"}`：对象没有报告版本，写明原因。

检查方**不得**猜测版本，也**不得**用检查日期、提交编号等代替对象没有报告的版本。

`publisher.official` 的值是检查方的记录，不是对发布者身份的担保。无法确认时**必须**写 `unknown`。

### 4.1 检查方

`checker` 说明是谁检查的。

| 成员 | 是否必需 | 内容 |
| --- | --- | --- |
| `name` | 必需 | 检查方的名称 |
| `tool` | 必需 | 所用工具的 `name` 和 `version` |
| `ruleSet` | 必需 | 规则集的 `id` 和 `version`；**应当**另给目录的 `url` 和 `digest`（IAP-6 第 7 节） |
| `contact` | 可选 | 联系方式，供被检查的一方回应（IAP-7） |
| `relationship` | 可选 | 与被检查接入的发布者的关系：`independent`、`commissioned`、`self` |

检查方**应当**给出 `contact` 和 `relationship`。`relationship` 是事实陈述，不是等级；三种关系都是允许的（IAP-7 第 4.4 节）。

## 5. 定义摘要

### 5.1 目的

定义摘要把证据绑定到“当时读到的那份说明”上。定义的任何改动都会改变摘要，使用方由此得知此前的证据是否仍然针对当前的定义。

### 5.2 计算

`definitions` 的每一项含三个成员：

| 成员 | 内容 |
| --- | --- |
| `kind` | 定义的种类，如 `mcp-tool`、`openapi-document`、`agent-card`、`skill-definition` |
| `name` | 定义的名称，在一条记录内唯一 |
| `digest` | 摘要对象 |

摘要对象含 `alg`、`value` 和 `canonicalization`：

- `alg` 当前只能是 `sha-256`。
- `value` 是 64 位小写十六进制字符串。
- `canonicalization` 说明摘要的输入：
  - `RFC8785`：把定义作为 JSON 值，按 RFC 8785 规范化后的字节；
  - `raw-bytes`：定义文件的原始字节，用于不是 JSON 的定义。

对 `mcp-tool`，被规范化的 JSON 值**必须**是服务器在工具列表中返回的该工具的完整对象，包括名称、描述、输入输出结构和注解。检查方**不得**在计算前删去任何成员。

RFC 8785 把所有数值当作 IEEE 754 双精度数。定义中含有不能用双精度数精确表示的整数时（例如 2^53 + 1），检查方**不得**舍入后计算，因为两个不同的整数会得到同一个摘要。它**必须**不为这份定义出具摘要，并在 `scope.notCovered` 中说明。规范化的测试向量见 IAP-4。

### 5.3 比较

两条记录中同名定义的摘要不同，表示定义发生了变化。使用方**应当**把针对旧摘要的检查结果视为“待复查”，而不是视为通过或不通过。

定义变化本身不表示有问题。

### 5.4 一份定义也没读到

检查有时读不到任何定义，例如端点没有应答，或者要求先登录。这样的检查仍然是一次真实的观察，**可以**出具记录。此时：

- `definitions` **必须**是空数组；
- **必须**给出 `definitionsUnreadReason`，写明原因；
- 检查结果**不得**带 `target`。

`definitions` 不为空时，**不得**出现 `definitionsUnreadReason`。

这样的记录没有绑定任何定义。使用方**不得**把它当作针对某一份定义的证据。

## 6. 检查结果

### 6.1 成员

`findings` 的每一项：

| 成员 | 是否必需 | 内容 |
| --- | --- | --- |
| `checkId` | 必需 | 检查项标识 |
| `title` | 可选 | 检查项的简短说明 |
| `target` | 可选 | 所针对的定义名称；针对整个对象时省略 |
| `source` | 必需 | 证据来源，见第 6.2 节 |
| `method` | 必需 | 方法：`deterministic`、`heuristic`、`model`、`manual` |
| `outcome` | 必需 | 结果，见第 6.3 节 |
| `reason` | 视情况 | 结果的原因 |
| `specRef` | 可选 | 所依据的规范：标题、地址、章节，以及该规范对这项性质的要求强度 `requirement`（`must`、`should`、`informative`） |
| `evidence` | 视情况 | 证据条目，每条含 `summary`，可带 `digest` 或 `url` |
| `verifiedBy` | 视情况 | 人工校验者的署名或编号 |
| `disclosure` | 视情况 | 细节暂缓披露时的说明，见 IAP-7 第 6 节 |

### 6.2 证据来源

| 代码 | 含义 |
| --- | --- |
| `documentation-reviewed` | 对照官方文档逐条核对 |
| `machine-checked` | 程序检测 |
| `human-verified` | 人复核，并署名负责 |

发布者自己的陈述不是检查结果，**不得**出现在 `findings` 中。它属于补充声明（第 7.2 节）。

不同来源的检查结果**必须**分别列出。检查方**不得**把它们合并成一项。

`specRef.requirement` 说的是所引规范的措辞有多强，不是对被检查对象的评价。它**不得**被用来给检查结果排等级。

### 6.3 结果

| 代码 | 含义 |
| --- | --- |
| `pass` | 这次观察到了这项性质 |
| `fail` | 这次观察到了相反的情况 |
| `review` | 启发式筛出的候选，需要人看 |
| `unknown` | 无法判定 |
| `skip` | 这项检查不适用于这个对象 |

规则：

1. `method` 为 `heuristic`（启发式筛查）或 `model`（语言模型的判断）时，`outcome` **不得**是 `fail`。它们筛出的候选写 `review`；没能进行时写 `unknown`，不适用时写 `skip`。要得出 `fail`，需要确定性的检查，或者一个署名的人。
2. `outcome` 为 `unknown` 或 `skip` 时，**必须**给出 `reason`。
3. `outcome` 为 `fail` 或 `review` 时，**必须**给出至少一条 `evidence`。
4. `source` 为 `human-verified` 时，`method` **必须**是 `manual`，并且**必须**给出 `verifiedBy`。
5. `source` 为 `machine-checked` 时，`method` **不得**是 `manual`。使用了语言模型的检查，`method` **必须**写 `model`，**不得**写成 `deterministic` 或 `heuristic`。
6. 检查方没有执行的检查项，**不得**写成 `pass`、`fail` 或 `skip`。它要么不出现，要么列入 `scope.notCovered`。

`pass` 只说明这一次、这一项的观察结果。它不延伸到其他检查项、其他版本和以后的时间。

### 6.4 范围

`scope` 说明这次检查看了什么、没看什么。

| 成员 | 是否必需 | 内容 |
| --- | --- | --- |
| `covered` | 必需 | 检查涉及的内容，至少一项 |
| `notCovered` | 必需 | 检查没有涉及的内容，至少一项 |
| `invokedCapabilities` | 必需 | 检查是否实际调用了对象的工具、操作或命令 |
| `conditionsOfCheck` | 可选 | 检查时的账号、环境、地域等条件 |

`notCovered` **不得**为空。没有任何检查覆盖一切。

`invokedCapabilities` 为 `false` 时，记录**不得**被表述为功能测试的结果。

### 6.5 时间

`time.startedAt` 和 `time.finishedAt` 是检查的起止时间，采用 RFC 3339 格式、UTC、精确到秒，例如 `2026-11-20T08:00:21Z`。

`time.validUntil` 可选，表示检查方建议的复查期限。超过期限不表示结果变成不通过，只表示**应当**复查。

## 7. 条件、补充声明、关系与外部证明

### 7.1 条件

条件把检查结果翻译成使用方关心的问题。`conditions` 的每一项：

| 成员 | 是否必需 | 内容 |
| --- | --- | --- |
| `id` | 必需 | 条件标识 |
| `statement` | 必需 | 条件的陈述，如“支持 OAuth” |
| `state` | 必需 | `met`（已满足）、`unmet`（未满足）、`unknown`（未知） |
| `basis` | 视情况 | 支撑该状态的 `checkId` 列表 |
| `reason` | 视情况 | 状态为未知的原因 |

规则：

1. `state` 为 `met` 或 `unmet` 时，**必须**给出非空的 `basis`。
2. `state` 为 `unknown` 时，**必须**给出 `reason`。
3. `state` 为 `met` 时，`basis` 指向的检查结果**必须**全部是 `pass`。
4. 没有检查结果支撑的条件，状态**必须**是 `unknown`。补充声明**不得**作为 `basis`。

### 7.2 补充声明

现有的描述格式没有承载某些连接前需要的信息，例如副作用、数据类别和所需权限。记录**可以**在 `declarations` 中转载发布者关于这些信息的陈述。

| 成员 | 是否必需 | 内容 |
| --- | --- | --- |
| `about` | 必需 | 所针对的定义名称；针对整个对象时为 `"*"` |
| `source` | 必需 | 固定为 `self-declared` |
| `declaredBy` | 必需 | 作出声明的一方 |
| `actions` | 可选 | IA-1 第 5 节的动作代码 |
| `sideEffects` | 可选 | 副作用 |
| `dataCategories` | 可选 | 涉及的数据类别 |
| `requiredPermissions` | 可选 | 所需权限 |
| `requiresConfirmation` | 可选 | 是否声明需要用户确认 |
| `returnsExternalContent` | 可选 | 是否声明返回的结果可能含有发布者不能控制的外部内容 |
| `sendsDataExternally` | 可选 | 是否声明交给它的数据可能离开发布者的系统 |

每条声明**必须**至少含一个可选成员。

声明是陈述，不是观察。使用方**不得**把声明当作检查结果。检查方如果核对了某项声明，**应当**把核对写成一项检查结果。

### 7.3 关系

`relations.supersedes` 给出本记录所替代的旧记录的标识。被替代的记录**不得**删除或修改；它仍然说明当时的情况。

`relations.withdrawn` 表示检查方撤回本记录，含撤回时间 `at` 和原因 `reason`。撤回的记录**不应**再被用作依据。更正和撤回的做法见 IAP-7 第 5 节。

### 7.4 外部证明引用

被检查的接入或它的发布者，可能持有别的机构出具的证书、审计报告或测试报告。记录**可以**在 `attestations` 中引用它们。

| 成员 | 是否必需 | 内容 |
| --- | --- | --- |
| `title` | 必需 | 证明的名称 |
| `issuer` | 必需 | 出具它的机构 |
| `scope` | 必需 | 它覆盖的范围，照出具机构的原话 |
| `standard` | 可选 | 所依据的标准 |
| `validFrom`、`validUntil` | 可选 | 有效期 |
| `url` | 可选 | 可以查到它的地址 |

引用不是核实。记录只是照录“有这样一份证明”，检查方没有核对它的真伪和现状，除非另有一项检查结果这样写明。

- 外部证明**不得**作为条件的 `basis`。
- 外部证明的范围往往与本记录的检查范围不同。使用方**不得**把两者当作同一件事。
- 引用**不得**带有本记录对该证明的评价。

## 8. 语义规则

下列规则无法由结构文件表达。记录**必须**全部满足。

| 编号 | 规则 |
| --- | --- |
| S1 | `time.finishedAt` 不早于 `time.startedAt` |
| S2 | 条件的 `basis` 中每个值都是本记录某项检查结果的 `checkId` |
| S3 | 检查结果的 `target` 是 `subject.definitions` 中某一项的 `name` |
| S4 | `relations.supersedes` 不等于本记录的 `recordId` |
| S5 | `checkId`、`target`、`source`、`verifiedBy` 的组合在一条记录内唯一。两位复核人对同一项各有结果时，两个结果都保留 |
| S6 | 状态为 `met` 的条件，其 `basis` 指向的检查结果全部为 `pass` |
| S7 | 补充声明的 `about` 是 `"*"` 或 `subject.definitions` 中某一项的 `name` |
| S8 | 存在 `time.validUntil` 时，它晚于 `time.finishedAt` |
| S9 | `subject.definitions` 中各项的 `name` 互不相同 |

## 9. 扩展

`extensions` 是一个对象，其成员名**必须**是反向域名形式的命名空间，例如 `com.example.runner`。

- 使用方遇到不认识的扩展时**必须**忽略它，转发记录时**必须**原样保留。
- 扩展**不得**改变本文规定的成员的含义。
- 扩展**不得**承载第 3.3 节禁止的内容。

除 `extensions` 外，0.x 版本的记录各对象不接受未规定的成员。

## 10. 安全考虑

**记录不是担保。** 记录说明检查方在某个时间看到了什么。它不保证对象是安全的，也不保证对象以后不变。

**记录可以是假的。** 未签名的记录不能证明出自谁手。即使签了名（IAP-2），签名也只证明来源和完整性，不证明内容为真。使用方**应当**根据检查方是谁来决定给记录多少分量。

**被检查的对象可能针对检查方。** 定义里的文字可能是为了误导检查程序或复核人员而写的。检查方**应当**把所读内容当作不可信数据处理。

**通过筛查不等于没有问题。** 启发式筛查读的是文字特征。有意规避的文字可能通过，无害的文字也可能被标出。

**语言模型的判断不可重现。** 同样的输入，模型可能给出不同的结果，也可能被所读的文字误导。所以它只能提出疑点，并且必须标明方法是 `model`。

**证据条目可能包含敏感内容。** 检查方**不得**在记录中放入密钥、令牌、个人信息或受限的业务数据。可复核不是泄露这些内容的理由。

**摘要可以被重放。** 一条针对旧定义的记录仍然是有效的记录。使用方**必须**自行重新计算当前定义的摘要并比较，不能只看记录是否存在。

## 11. 隐私考虑

- `verifiedBy` **可以**是编号而不是姓名。
- `scope.conditionsOfCheck` 中不应包含可识别个人的账号。
- 标识里可能带有内部主机名或路径。公开记录之前**应当**确认它不泄露未公开的信息。

## 12. 登记考虑

本文使用 IA-1 登记的形态、动作、结果、条件状态、证据来源、方法、标识体系、定义种类和检查方关系代码。新增代码按 IAP-0 的流程进行。

媒体类型和约定路径由 IAP-3 规定。

## 13. 示例（说明性）

完整示例见 `examples/valid/`，无效示例及其被拒绝的原因见 `examples/invalid/manifest.json`。所有示例均为虚构。

一条最小的记录：

```json
{
  "iapVersion": "0.1-draft",
  "recordId": "urn:uuid:5b0c2a1e-6d7f-4c3a-9e2b-1f0a8d4c7b61",
  "subject": {
    "ref": {"scheme": "url", "value": "https://inventory.example.com/mcp"},
    "form": "mcp",
    "version": {"value": "2.3.1"},
    "definitions": [
      {"kind": "mcp-tool", "name": "query_inventory",
       "digest": {"alg": "sha-256", "value": "（64 位十六进制）", "canonicalization": "RFC8785"}}
    ]
  },
  "checker": {
    "name": "Example Checker Team",
    "tool": {"name": "example-ia-checker", "version": "0.3.0"},
    "ruleSet": {"id": "example-rules", "version": "2026.11"}
  },
  "scope": {
    "covered": ["Handshake and tool list"],
    "notCovered": ["No tool was called"],
    "invokedCapabilities": false
  },
  "time": {"startedAt": "2026-11-20T08:00:00Z", "finishedAt": "2026-11-20T08:00:21Z"},
  "findings": [
    {"checkId": "TOOL-NAMES-UNIQUE", "source": "machine-checked", "method": "deterministic", "outcome": "pass"}
  ]
}
```

## 附录 A　与 capalens-ia-check 报告的对应（说明性）

capalens-ia-check 的 JSON 报告（`capalens-ia-check.report/1`）不是 IAP 记录。该工具另有导出功能，把一次检查写成本文规定的记录。下表已对照工具的报告结构文件和导出实现逐项核对（2026-11-22，本地分支，尚未发布）。

| IAP-1 | 工具中的来源 | 说明 |
| --- | --- | --- |
| `subject.ref` | 目标地址；本地文件由使用者给出 | 本地路径没有全局标识。使用者不给标识时，工具不出具记录 |
| `subject.form` | 目标种类 | mcp→`mcp`，openapi→`web_api`，agent-card→`a2a`，skill→`skill` |
| `subject.version` | 对象自己报告的版本 | 没有报告时写原因；Skills 格式没有版本字段 |
| `subject.definitions` | 检查时读到的定义 | MCP 的工具、提示词、资源按 RFC 8785 取摘要；OpenAPI 文档、Agent Card、`SKILL.md` 按原始字节取摘要 |
| `definitionsUnreadReason` | 端点不应答、要求登录等 | 第 5.4 节 |
| `checker.name` | 使用者给出 | 工具不猜测是谁在检查 |
| `checker.ruleSet` | 检查项目录，版本同工具版本 | |
| `findings[].outcome` | 五种结果 | 取值相同 |
| `findings[].method` | 检查项的级别 | 级别为 heuristic 的写 `heuristic`，其余写 `deterministic` |
| `findings[].source` | — | 一律是 `machine-checked` |
| `findings[].specRef` | 每项检查的规范出处和级别 | must、should 照录；heuristic、info 写 `informative` |
| `findings[].evidence` | 结果的说明和证据 | `fail`、`review` 必带 |
| `scope.notCovered` | 按目标种类给出，加上未能取摘要的定义 | |
| `scope.invokedCapabilities` | — | 一律是 `false`，工具不调用任何能力 |
| `scope.conditionsOfCheck` | 请求是否带了凭证，或者是本地文件 | |
| `time.validUntil` | 无 | 工具不给复查期限 |
| `conditions`、`declarations` | 无 | 工具只观察，不下结论，也不转载发布者的陈述 |
| 签名（IAP-2） | 无 | 工具不签名，只验证 |

核对中发现并已改正的三处：

1. 工具报告里原有的工具定义摘要不是严格的 RFC 8785（成员名按码点排序，数值按 Python 的写法）。两者对常见的定义结果相同，对含非基本平面字符的成员名和浮点数不同。导出的记录重新按 RFC 8785 计算，不沿用报告里的值。
2. 本文原先规定启发式检查只能给出 `pass` 或 `review`。实际的启发式检查也会“不适用”或“没能进行”，所以改为“不得给出 `fail`”（第 6.3 节规则 1）。
3. 本文原先要求至少有一份定义摘要。端点不应答时一份也读不到，但这次检查仍然是真实的观察，所以增加了第 5.4 节。

## 变更记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| 0.1-draft | 2026-11-22 | 首个编辑草案 |
| 0.1-draft | 2026-11-22 | 对照实现后修订：启发式检查改为“不得给出 `fail`”；增加第 5.4 节（一份定义也没读到）；`specRef` 增加 `requirement`；说明不能精确表示的整数怎样处理；附录 A 改为已核对的对应表。编辑草案阶段不公开，版本号不变 |
| 0.1-draft | 2026-11-30 | 第一版公开草案：增加 `language`、检查方的联系方式与关系、规则集目录的绑定、`model` 方法、暂缓披露、两项补充声明、外部证明引用；S5 改为允许两位复核人各有结果 |
