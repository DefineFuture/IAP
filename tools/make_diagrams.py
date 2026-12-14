"""Draw the three diagrams of the overview (specs/IAP.md) as SVG.

Usage: python tools/make_diagrams.py            then: python tools/render_png.py specs/images <ascii work folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svgkit import SUB, Svg, W  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "specs" / "images"


def suite() -> Svg:
    g = Svg("iap-suite", 640, "IAP 的文件体系", "十份文件，共用一个版本号。每份可以单独实现")
    g.card(40, 96, 1120, 96, "IAP　总纲", ["十二条原则 · 角色 · 对象 · 操作 · 流程 · 与现有协议的关系"], "teal", emph=True,
           head_h=40)
    rows = [
        (212, 128, [("IA-1　术语与标识", "blue", ["什么算智能接入", "形态、动作、怎样指明一条接入"]),
                    ("IAP-1　证据记录", "green", ["一次检查的完整记录", "对谁、谁查的、查了什么、没查什么"]),
                    ("IAP-6　检查项目录", "green", ["规则集公开成数据", "每一项看的是什么性质"]),
                    ("IAP-7　回应、更正与披露", "green", ["被检查的一方怎样回应", "未修复的问题怎样披露"])]),
        (360, 128, [("IAP-2　签名", "amber", ["in-toto 声明、DSSE 信封", "证明来源和完整性，不证明内容为真"]),
                    ("IAP-3　发现与传输", "amber", ["静态文件和索引", "不需要运行任何服务"]),
                    ("IAP-5　使用方处理模型", "orange", ["证据现在还能不能用", "逐条评估，怎样呈现给人和模型"])]),
        (508, 100, [("IAP-4　一致性与测试", "gray", ["七个角色，105 个测试向量条目；不设认证"]),
                    ("IAP-0　治理与流程", "gray", ["成熟度阶段、版本、修改流程、名称与许可"])]),
    ]
    for y, h, cards in rows:
        n = len(cards)
        w = (1120 - (n - 1) * 20) / n
        for i, (head, scheme, body) in enumerate(cards):
            g.card(40 + i * (w + 20), y, w, h, head, body, scheme, head_h=38, head_size=15.5, body_size=13.5, gap=5)
    return g


def flow() -> Svg:
    g = Svg("iap-flow", 430, "从检查到使用", "每一步由谁来做。调用和凭据不经过其中任何一步")
    cards = [("发布者", "gray", ["发布一条接入", ("写它的定义", {"fill": SUB})]),
             ("检查方", "blue", ["读定义，算摘要", "逐项检查，出具记录", ("签名", {"fill": SUB})]),
             ("公布方", "amber", ["把记录、公钥、目录", "列入索引", ("通常就是检查方", {"fill": SUB})]),
             ("使用方", "teal", ["查找，校验，验证", "重新算摘要并比对", "对照自己的要求评估"]),
             ("人", "orange", ["看到结果和“没查什么”", ("作出决定", {"bold": True})])]
    y, h, w, step = 100, 170, 192, 232
    for i, (head, scheme, body) in enumerate(cards):
        x = 40 + i * step
        g.card(x, y, w, h, head, body, scheme, emph=(i == 4), head_size=17, body_size=13.5, gap=6)
        if i < 4:
            g.arrow(x + w + 5, y + h / 2, x + step - 5, y + h / 2)
    # the publisher answers the checker: a dashed path under the cards
    g.path(f"M{40 + w / 2},{y + h + 6} V{y + h + 52} H{40 + step + w / 2} V{y + h + 10}", color="gray", dash="6 5")
    g.text(40 + w / 2 + 120, y + h + 74, "回应：不同意、已修正、补充说明，与记录放在一起", size=13.5, fill=SUB, anchor="middle")
    g.foot("证据供人和 AI 作判断，但不替他们作判断。查到证据，不等于获得许可。", y=392)
    return g


def consume() -> Svg:
    g = Svg("iap-consume", 400, "连接之前的处理", "六步按顺序做。第三步不能省：记录存在，不说明它针对的是眼前这份定义")
    steps = [("1　校验", "blue", ["是不是一条写法正确的记录"]),
             ("2　验证", "blue", ["要求签名时：出自我接受的密钥吗"]),
             ("3　比对", "teal", ["重新计算现在的定义摘要，与记录比较"]),
             ("4　定状态", "teal", ["当前、待复查、过期、已撤回……"]),
             ("5　评估", "amber", ["对照自己的要求逐条得出|已满足、未满足|或未知"]),
             ("6　呈现", "orange", ["给人看，或交给模型：同一份内容"])]
    y, h, w, step = 104, 164, 160, 192
    for i, (head, scheme, body) in enumerate(steps):
        x = 40 + i * step
        g.card(x, y, w, h, head, body, scheme, emph=(i == 2), head_size=16, body_size=13.5, gap=6)
        if i < 5:
            g.arrow(x + w + 4, y + h / 2, x + step - 4, y + h / 2)
    g.foot("证据不是“当前”状态时，每一条要求都是未知：旧的“通过”不作数，旧的“不通过”也不作数。", y=306)
    g.foot("评估里没有总的判定。连不连，由人，或由人事先设定的策略决定。", y=330)
    return g


def suite_en() -> Svg:
    g = Svg("iap-suite", 668, "The IAP documents", "Ten documents with one version number. Each can be implemented on its own")
    g.card(40, 96, 1120, 96, "IAP   Overview", ["Twelve principles · roles · objects · operations · flows · relation to existing protocols"],
           "teal", emph=True, head_h=40)
    rows = [
        (212, 156, [("IA-1   Terms", "blue", ["What counts as an Intelligent Access", "Forms, actions, how to refer to one"]),
                    ("IAP-1   Evidence record", "green", ["The complete record of one check", "Who, what was checked, what was not"]),
                    ("IAP-6   Check catalogues", "green", ["A rule set published as data", "What each check looks at"]),
                    ("IAP-7   Responses", "green", ["How the checked party responds", "Corrections; unfixed weaknesses"])]),
        (388, 128, [("IAP-2   Signing", "amber", ["in-toto statement, DSSE envelope", "Shows origin and integrity, not truth"]),
                    ("IAP-3   Discovery and transport", "amber", ["Static files and an index", "No service to run"]),
                    ("IAP-5   Consumer processing", "orange", ["Can the evidence be used now", "Evaluation; showing it to people and models"])]),
        (536, 100, [("IAP-4   Conformance and testing", "gray", ["Seven roles, 105 vector entries; no certification"]),
                    ("IAP-0   Governance and process", "gray", ["Maturity stages, versions, change process, names, licences"])]),
    ]
    for y, h, cards in rows:
        n = len(cards)
        w = (1120 - (n - 1) * 20) / n
        for i, (head, scheme, body) in enumerate(cards):
            g.card(40 + i * (w + 20), y, w, h, head, body, scheme, head_h=38, head_size=15.5, body_size=13.5, gap=5)
    return g


def flow_en() -> Svg:
    g = Svg("iap-flow", 480, "From check to use", "Who does each step. No call and no credential passes through any of them")
    cards = [("Publisher", "gray", ["Publishes an access", ("Writes its definitions", {"fill": SUB})]),
             ("Checker", "blue", ["Reads definitions, computes digests", "Checks, issues a record", ("Signs", {"fill": SUB})]),
             ("Index publisher", "amber", ["Lists records, keys and catalogues in an index", ("Usually the checker", {"fill": SUB})]),
             ("Consumer", "teal", ["Finds, validates, verifies", "Recomputes digests and compares", "Evaluates its own requirements"]),
             ("Person", "orange", ["Sees the result and what was not checked", ("Decides", {"bold": True})])]
    y, h, w, step = 100, 220, 192, 232
    for i, (head, scheme, body) in enumerate(cards):
        x = 40 + i * step
        g.card(x, y, w, h, head, body, scheme, emph=(i == 4), head_size=17, body_size=13.5, gap=6)
        if i < 4:
            g.arrow(x + w + 5, y + h / 2, x + step - 5, y + h / 2)
    g.path(f"M{40 + w / 2},{y + h + 6} V{y + h + 52} H{40 + step + w / 2} V{y + h + 10}", color="gray", dash="6 5")
    g.text(40 + w / 2 + 116, y + h + 74, "Response: dispute, fixed, context — kept with the record", size=13.5, fill=SUB,
           anchor="middle")
    g.foot("Evidence serves the judgement of people and AI; it does not replace it. Finding evidence is not permission.", y=442)
    return g


def consume_en() -> Svg:
    g = Svg("iap-consume", 440, "Before connecting",
            "Six steps, in order. Step three cannot be skipped: that a record exists does not show it is about the definition at hand")
    steps = [("1   Validate", "blue", ["Is it a correctly written record"]),
             ("2   Verify", "blue", ["If a signature is required: is it from a key I accept"]),
             ("3   Compare", "teal", ["Recompute the digests of the current definitions"]),
             ("4   Status", "teal", ["Current, stale, expired, withdrawn …"]),
             ("5   Evaluate", "amber", ["Each of my requirements: satisfied, unsatisfied, unknown"]),
             ("6   Present", "orange", ["To a person or to a model: the same content"])]
    y, h, w, step = 104, 200, 160, 192
    for i, (head, scheme, body) in enumerate(steps):
        x = 40 + i * step
        g.card(x, y, w, h, head, body, scheme, emph=(i == 2), head_size=16, body_size=13.5, gap=6)
        if i < 5:
            g.arrow(x + w + 4, y + h / 2, x + step - 4, y + h / 2)
    g.foot("When the evidence is not current, every requirement is unknown: an old pass does not count, nor does an old fail.", y=358)
    g.foot("An evaluation has no overall verdict. Whether to connect is decided by a person, or by a policy a person set.", y=382)
    return g


if __name__ == "__main__":
    for folder, lang, fns in ((OUT, "zh", (suite, flow, consume)),
                              (OUT.parent / "en" / "images", "en", (suite_en, flow_en, consume_en))):
        folder.mkdir(parents=True, exist_ok=True)
        for fn in fns:
            g = fn()
            (folder / f"{g.name}.{lang}.svg").write_text(g.render(), encoding="utf-8", newline="\n")
            print(f"{g.name}.{lang}.svg  {W}x{g.h}")
