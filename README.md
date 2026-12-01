# Hanzi-Native Lab（原生汉字四维表征实验室）

> 从第一性原理重构汉字 AI 的数据最小单元：用 **形（IDS 拓扑树）· 势（毛笔矢量动力学）· 音（历时声韵与发音部位）· 义（字源本义）** 替代扁平的 1D Token 与像素网格。

## 项目愿景

现代通用大模型本质上是为拼音文字设计的 1D 线性符号机器，将汉字拍扁为孤立 ID，丢掉了汉字作为二维视觉拓扑、历时声韵网络与具身意象图谱的立体结构。本项目旨在基于 **单卡 RTX 4090 (24GB)** 与公开/本地古籍语料，分两阶段探索原生汉字小模型：

1. **统一底座 · Hanzi-4D 汉字四维基因库**：融合 CJKVI IDS、MakeMeAHanzi 标准笔顺骨架、《广韵》/上古音韵及《说文解字》字源，为约 20,000 汉字建立结构化四维基因表。
2. **阶段一 · StrokeFlow 原生书法造字模型 (~50M)**：以“IDS 结构树 + 连续毛笔笔触动力学轨迹”为最小单元，实现少样本（10~20 字）延伸整套字库、风格潜空间插值创造全新自定义字体，并一键导出标准 `.ttf / .otf` 字体文件。
3. **阶段二 · Hanzi-Native-LM 原生汉字文言文模型 (200M / 1.5B-3B)**：复用阶段一的字形编码器，以 `Hanzi-4D` 门控融合输入层替代传统 BPE，通过对古籍进行时空锚定、经注对齐、无标点断句与通假还原等“分形展开”自训练，验证极小参数在古籍训诂与生僻字零样本推理上的涌现潜力。

## 完整开发与架构方案

- 📄 **[原生汉字四维表征：书法造字与古籍文言文模型完整开发方案](docs/hanzi_native_model_plan.md)**
- 📄 **[基于“理·象·数”结构的原生命理推演 Agent 架构方案](docs/lixiangshu_agent_architecture.md)**

## 仓库结构

```text
hanzi-native-lab/
├── docs/
│   ├── hanzi_native_model_plan.md       # 原生汉字四维表征与 4090 自训练开发方案
│   └── lixiangshu_agent_architecture.md # 理·象·数神经符号 Agent 架构方案
├── services/
│   └── lixiangshu-agent/                # 已可运行的「理·象·数」基础能力服务 (REST API / Web / MCP / CLI)
├── configs/                             # 基因库与模型训练配置（待初始化）
├── src/
│   ├── genome/                          # 模块一：Hanzi-4D 四维基因库构建
│   ├── calligraphy/                     # 模块二：StrokeFlow 矢量书法造字模型
│   ├── lm/                              # 模块三：Hanzi-Native-LM 原生文言文模型
│   └── eval/                            # 模块四：对照实验与评测套件
└── scripts/                             # 数据与训练流水线脚本
```

## 快速体验基础能力服务 (`services/lixiangshu-agent`)

```bash
cd services/lixiangshu-agent
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m lixiangshu serve --host 127.0.0.1 --port 8765
```

浏览器访问 `http://127.0.0.1:8765` 即可使用内置 Web 工作台（支持奇门/八字排盘与动力学图、跨周期 Ticket 复盘及 7 日水下脉动 API）。

## 路线图

- [x] 完成核心理论推演与端到端工程开发方案
- [x] 落地 `services/lixiangshu-agent` 神经符号基础能力服务（含 REST API、Web 应用与 MCP Server）
- [ ] **Week 1-2**：构建 `Hanzi-4D` 汉字四维基因库与古籍语料分形清洗管线
- [ ] **Week 3-5**：完成 4090 `StrokeFlow` 矢量书法造字 MVP 与 `.ttf` 导出闭环
- [ ] **Week 6-8**：完成 200M 原生文言文模型（`Hanzi-4D` vs `BPE`）对照预训练实验
- [ ] **Week 9-10**：基于 1.5B/3B 底座外挂 `Hanzi-4D Adapter` 并对接古籍断言图生态
