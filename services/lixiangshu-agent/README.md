# 理·象·数原生命理推演 Agent (`lixiangshu-agent`)

融合 **NousResearch Hermes Agent**（脑身分离 / SQLite FTS5 记忆 / MCP / 轨迹导出）与 **DeepSeek SuperAgent**（事件驱动 / Router 护栏 / 跨周期 Ticket 生命周期）的神经符号推演框架。

## 核心三层结构

1. **【数】层 (`lixiangshu.shushu`)**：100% 确定性天文节气/真太阳时排盘（八字四柱 + 奇门九宫四盘）与五行生克/刑冲合害**耦合动力学图算子**，内置标准 stdio JSON-RPC MCP Server，**严禁 LLM 心算排盘**。
2. **【象】层 (`lixiangshu.memory`)**：五行/十神/九星/八门/八神的低维潜空间原型词典（Archetypes）+ SQLite FTS5 混合记忆与古籍原文核验库（可直接索引 `01易藏` 典籍）。
3. **【理】层与调度外壳 (`lixiangshu.harness` & `lixiangshu.brain`)**：
   - `RouterGuard`：反宿命论与合规护栏；
   - `TicketManager`：支持 `OPEN -> TRACKING -> FEEDBACK -> VERIFIED` 跨周期应期验准与 ShareGPT/RL 轨迹导出；
   - `SolarClock`：节气与干支相位扫描器，只在关键相变窗口介入；
   - `BrainProtocol`：数-象-境四步结构化推演协议，支持 DeepSeek API 或本地 4090 OpenAI 兼容接口热切换。

## 快速开始

```bash
# 1. 运行单元测试
PYTHONPATH=src python -m unittest discover -s tests -v

# 2. 八字排盘 + 动力学图分析
PYTHONPATH=src python -m lixiangshu bazi --birth "1992-08-15T14:30:00" --lon 116.4 --gender male

# 3. 奇门遁甲排盘 + 动力学图分析
PYTHONPATH=src python -m lixiangshu qimen --time "2026-12-01T12:30:00"

# 4. 完整「理·象·数」推演并生成跨周期 Ticket（本地模式或配置 DEEPSEEK_API_KEY）
PYTHONPATH=src python -m lixiangshu consult --question "今年是否适合辞职与合伙人独立创业？" --time "2026-12-01T12:30:00"

# 5. 启动标准 MCP Server（供 Hermes / DeepSeek / Claude / IDE 客户端直接挂载）
PYTHONPATH=src python -m lixiangshu mcp
```
