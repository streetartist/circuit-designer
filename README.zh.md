# Circuit Designer

[English](README.md) | **中文**

基于声明式 Circuit DSL 生成、审查和验证电子电路的结构化工作流工具。

## 功能概述

该工具允许你用结构化 JSON/YAML 格式（**Circuit DSL**）描述电路，然后从单一数据源生成多种设计产物：

| 输出产物 | 用途 | 脚本 |
|--------|---------|--------|
| SVG 原理图 | 可视化电路图 | `render_schemdraw_svg.py`、`render_schematic_svg.py`、`render_intent_svg.py` |
| SPICE 网表 | 模拟电路仿真 | `emit_spice.py` |
| 仿真结果 | 运行 ngspice 并收集波形 | `run_ngspice.py` |
| KiCad 原理图 | 在 KiCad EDA 中打开 | `emit_kicad_sch.py` |
| KiCad PCB | 初始板级布局 | `emit_kicad_pcb.py` |
| ERC/DRC 检查 | 电气/设计规则检查 | `run_kicad_checks.py` |

## 快速开始

### 1. 编写 Circuit DSL

电路使用 JSON 或 YAML 描述。以下是最小示例：

```json
{
  "version": "1.0",
  "project": { "name": "rc_lowpass" },
  "components": [
    { "ref": "R1", "type": "resistor", "value": "10k" },
    { "ref": "C1", "type": "capacitor", "value": "100n" },
    { "ref": "V1", "type": "vsource", "value": "5V" }
  ],
  "nets": [
    { "name": "IN", "pins": ["V1.+", "R1.1"] },
    { "name": "OUT", "pins": ["R1.2", "C1.1"] },
    { "name": "GND", "pins": ["V1.-", "C1.2"] }
  ]
}
```

更多完整示例见 `examples/` 目录，包括运放放大器、555 定时器、Buck 变换器、文氏桥振荡器等。

### 2. 验证 DSL

```bash
python scripts/validate_dsl.py design.json
```

### 3. 生成输出

```bash
# SVG 原理图（模拟电路使用 motif 驱动渲染）
python scripts/render_schemdraw_svg.py design.json --out build/schematic.svg

# SPICE 网表
python scripts/emit_spice.py design.json --out build/circuit.cir

# 运行仿真
python scripts/run_ngspice.py build/circuit.cir --out-dir build/sim

# KiCad 工程
python scripts/emit_kicad_sch.py design.json --out-dir build/kicad
python scripts/emit_kicad_pcb.py design.json --out-dir build/kicad
```

或使用完整流水线一键生成：

```bash
python scripts/circuit_pipeline.py design.json --out-dir build
```

## 设计工作流理念

1. **DSL 优先** — 在 DSL 中捕获需求和设计意图，而非生成文件中。
2. **尽早验证** — 在下游生成前运行 `validate_dsl.py`。
3. **自动补全** — 使用 `complete_circuit.py` 自动填充常见 motif（去耦、反馈、旁路）。
4. **按需生成** — 仅生成当前阶段需要的输出产物。
5. **修复 DSL** — 出现问题时更新 DSL 并重新生成。生成文件是一次性的。

## 项目结构

```
.
├── agents/              # Agent 配置
├── assets/              # KiCad 模板、封装/符号映射、网络类
├── examples/            # 示例电路（JSON + 渲染后的 SVG）
├── references/          # 设计指南和 DSL 文档
│   ├── dsl-schema.md          # DSL 规范
│   ├── analog-patterns.md     # 运放、滤波器、振荡器模式
│   ├── power-design.md        # 稳压器、保护、去耦
│   ├── digital-interfaces.md  # MCU、USB、以太网、DDR
│   ├── pcb-layout-rules.md    # 布局和布线约束
│   ├── kicad-generation.md    # KiCad 输出工作流
│   ├── simulation-tests.md    # SPICE 分析和通过/失败检查
│   └── examples.md            # 紧凑的使用示例
├── scripts/             # 生成和验证脚本
│   ├── circuitdsl.py          # 共享 DSL 辅助函数
│   ├── validate_dsl.py        # 模式验证
│   ├── complete_circuit.py    # 自动补全常见 motif
│   ├── circuit_pipeline.py    # 一键流水线运行
│   ├── render_*.py            # SVG 渲染器（Schemdraw、意图、布局）
│   ├── emit_spice.py          # SPICE 网表导出
│   ├── run_ngspice.py         # 仿真运行器
│   ├── emit_kicad_sch.py      # KiCad 原理图导出
│   ├── emit_kicad_pcb.py      # KiCad PCB 导出
│   ├── run_kicad_checks.py    # ERC/DRC 包装器
│   └── schematic_motifs.py    # 可复用模拟原理图 motif
└── SKILL.md             # AI Agent 详细技能参考
```

## 设计参考文献

设计前请参阅相关参考文档：

| 主题 | 参考文档 |
|-------|-----------|
| DSL 格式 | `references/dsl-schema.md` |
| 模拟电路（滤波器、运放、振荡器） | `references/analog-patterns.md` |
| 电源（稳压器、保护、电源树） | `references/power-design.md` |
| 数字电路（MCU、Linux/SOM、USB、以太网） | `references/digital-interfaces.md` |
| PCB 布局和布线 | `references/pcb-layout-rules.md` |
| KiCad 生成工作流 | `references/kicad-generation.md` |
| 仿真设置 | `references/simulation-tests.md` |

## 环境要求

- Python 3.10+
- 可选：PyYAML（用于 YAML DSL 输入）
- 可选：ngspice（用于运行仿真）
- 可选：KiCad 7+（用于 ERC/DRC 检查和打开原理图/PCB）

## 安全提示

- 涉及**市电电压**、**大电流电源**、**SELV 以上电池**、**医疗/安全设备**、**射频**、**DDR**、**PCIe**、**USB 3+** 或 **Linux/SoC 设计**的电路在使用前需要明确审查。
- 不要凭空编造引脚定义、封装数据、阻抗规则或电源时序。请使用数据手册和厂商参考设计。
- 生成的 KiCad/PCB 文件是**脚手架**，不是可直接量产的成品设计。务必审查布局、散热和 EMI 等方面。

## 许可证

GPL-3.0
