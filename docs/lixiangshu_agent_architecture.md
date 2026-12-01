# 基于“理·象·数”结构的原生命理推演 Agent 架构方案

> [!IMPORTANT]
> **架构定位**：融合 **DeepSeek SuperAgent (`dsh-superagent-prototype`)** 的事件驱动与跨周期工单架构、**NousResearch Hermes Agent (`hermes-agent`)** 的“身体/大脑分离 + 持久化记忆 + 自进化技能 + RL 轨迹”机制，以及**“数（确定性动力学）→ 象（原型映射）→ 理（DeepSeek 策略推演）”**的神经符号强先验，打造一个**排盘零幻觉、支持跨节气主动追踪、能随现实反馈自我进化的原生术数推演 Agent**。

---

## 一、 三大核心范式的精准融合

传统“AI 算命”只是给大模型套一层 Prompt，存在三大死穴：**排盘必错（LLM 不会模运算与空间置换）**、**聊完即忘（无法跨月/跨年验准复盘）**、**泛泛而谈（脱离真实处境的巴纳姆效应）**。

通过拆解吸收两个顶级开源 Agent 框架与“理象数”强先验，我们把每个模块的职责切得一清二楚：

| 借鉴源 | 核心设计哲学 | 在原生命理 Agent 中的具体映射 |
| :--- | :--- | :--- |
| **DeepSeek SuperAgent**<br>(`deepseek-ai/dsh-superagent-prototype`) | **Always-on 事件驱动 + Cordis 插件运行时 + Router/Worker + Ticket 生命周期** | 1. **节气/流时时钟源（Temporal Source）**：时间相位本身成为事件源，只在触发命盘“相变窗口”时主动介入，绝不打扰；<br>2. **Ticket 跨周期应期追踪**：一次重要问事（如“今年创业决策”）建为一个长期 Ticket，跨月追踪“起局→现实反馈→复盘验准”；<br>3. **Router 安全护栏**：强制拦截宿命论/医疗/违法诱导，限定为“局势与博弈推演”。 |
| **Hermes Agent**<br>(`NousResearch/hermes-agent`) | **Harness is the Body, Model is the Brain + SQLite FTS5 记忆 + Auto-saved Skills + RL 轨迹导出** | 1. **脑身分离**：推理大脑可随时在 DeepSeek-R1/V3 与本地 4090 原生古籍模型间热切换，不丢用户命盘与历史复盘；<br>2. **SQLite FTS5 混合记忆**：本地检索用户长期命盘档案 + `01易藏-0195部` 古籍原文；<br>3. **自进化 Skill + RL 飞轮**：将经过现实反馈验准的“象-境映射”沉淀为 Skill 与轨迹数据，反哺模型微调。 |
| **“理·象·数”三层强先验**<br>（Neuro-Symbolic Core） | **数算结构、象做压缩、理接现实** | 1. **数引擎（MCP 工具）**：100% 确定性排盘与五行/奇门动力学图计算，**严禁 LLM 心算**；<br>2. **象词典（Latent Prototypes）**：将干支/九星/八门/八神抽象为低维动力学原型；<br>3. **理推演（Brain）**：结合用户真实处境做结构化博弈推演与三档路径分析。 |

---

## 二、 全景系统架构

```mermaid
flowchart TB
    subgraph SRC["1. Sources 事件监听层 (SuperAgent 模式)"]
        S1["对话入口 (CLI / 微信小程序 / Web)"]
        S2["节气与干支相位时钟 (Cron / Phase Watcher)"]
        S3["现实反馈回传 (用户事后复盘打卡)"]
    end

    subgraph ROUTE["2. Router & Guardrails 路由与护栏"]
        R1["意图识别 & 权限校验"]
        R2["认知护栏 (禁宿命铁口/禁医疗赌博/强制结构化推演)"]
    end

    subgraph STATE["3. Ticket 生命周期与 Hermes 持久化身体"]
        T1["Ticket 状态机<br/>OPEN(起局) -> TRACKING(应期监测) -> FEEDBACK(验准) -> CLOSED"]
        M1["Hermes SQLite + FTS5<br/>(用户档案 / 历次命盘 / 01易藏典籍库)"]
        SK["Auto-saved Skill Engine<br/>(沉淀高验准率取象与断局范式)"]
    end

    subgraph WORKER["4. Isolated Workers 神经符号核心 (理·象·数)"]
        W1["【数】Symbolic Engine (MCP)<br/>真太阳时 / 八字 / 奇门排盘 + 五行生克动力学图"]
        W2["【象】Archetype Mapper<br/>低维原型向量 + 01易藏原文核验"]
        W3["【理】DeepSeek Brain (可热插拔)<br/>数-象-境条件解码 -> 局势张力 / 三档演进 / 行动清单"]
    end

    subgraph OUT["5. Outbox & MLOps 闭环"]
        O1["多端输出 & Web Panel (可视化命盘/动力学图/复盘面板)"]
        O2["Trajectory Export (ShareGPT / RLVR 轨迹沉淀 -> 反哺 4090 微调)"]
    end

    S1 & S2 & S3 --> R1 --> R2 --> T1
    T1 <--> M1 & SK
    T1 --> W1 --> W2 --> W3
    W3 --> O1
    T1 -.验准轨迹.-> O2
```

---

## 三、 “理·象·数”核心三层工程设计

### 3.1 【数】层：确定性符号与动力学图引擎（标准 MCP Server）

遵循 Hermes 的 MCP 工具范式，把所有数学、天文历法、空间置换做成独立的 Python/TS MCP 服务（`mcp-shushu-engine`），**彻底剥夺 LLM 自行排盘的权利**。

暴露 4 个核心原子工具：
1. `cast_bazi(birth_iso, lon, lat, gender)`：真太阳时校正 → 精确节气黄经换月 → 输出四柱、藏干、十神、大运、流年干支。
2. `cast_qimen(event_iso, method="chaibu"|"zhirun")`：计算局数、符使、洛书九宫的天盘/地盘干支、九星、八门、八神、空亡、马星。
3. `compute_dynamics_graph(chart_json, target_time_iso)`：**核心强先验算子**！将命盘/奇门盘编译为带权有向动力学图：
   * **节点（Nodes）**：四柱干支或九宫宫位（附带旺相休囚死权重）。
   * **边（Edges）**：相生（$+1$ 正反馈）、相克（$+2$ 负反馈）、合化（耦合）、刑冲（高张力冲突）、伏吟/反吟（共振/反转）。
   * **输出指标**：全局能量熵、核心失衡点（病药节点）、当前时间相位触发的**相变边（Phase-Transition Edges）**。
4. `scan_phase_windows(user_chart, start_date, end_date)`：供 SuperAgent 后台时钟调用，扫描未来 12 个月内触发强刑冲/关键节气转换的时间窗口。

**`compute_dynamics_graph` 输出示例（喂给大脑的强先验输入）：**
```json
{
  "system": "qimen_chaibu",
  "focal_palace": "离九宫",
  "channels": {
    "tianpan": "丙", "dipan": "庚",
    "star": "天英", "door": "景门", "deity": "九天"
  },
  "dynamics": {
    "energy_state": "overheated_high_divergence",
    "tension_edges": [
      {"from": "坎一宫(水)", "to": "离九宫(火)", "type": "对冲克制", "strength": 0.85}
    ],
    "bottleneck": "高维扩张与展示欲极强(九天+景门)，但底层资金/根基宫位受冲(坎宫压制)",
    "phase_trigger": "冬至前后水旺，矛盾显化"
  }
}
```

### 3.2 【象】层：原型词典与古籍核验层（Hermes Memory + FTS5）

借鉴 Hermes 的 `SQLite + FTS5` 混合记忆与古籍原文核验原则：
* **原型基向量表（`archetypes.yaml`）**：为五行、十神、九星、八门、八神、六十四卦建立统一的动力学原型定义（包含：`动力学特征`、`正向表现`、`失衡风险`、`商业/职场/关系/健康四域现代映射`）。
* **古籍原文索引（`yicang_fts5.db`）**：将本地 `01易藏-0195部`（49部易经 + 146部术数）切条入库。每当大脑引用《渊海子平》《滴天髓》《奇门遁甲统宗》或《周易》卦爻辞时，必须经过 FTS5 精确检索核验，**绝不编造古籍原文**。

### 3.3 【理】层：DeepSeek 推理大脑与“数-象-境”条件解码

遵循 Hermes 的 **Model Abstraction Layer**，默认接入 DeepSeek（如 DeepSeek-R1 负责深度局势推演，DeepSeek-V3 负责快速路由与多轮问答），未来可一键切换为你在 4090 上自训的原生汉字文言文模型。

大脑的思考链被强制结构化为四步（对应你的 `guji-decision-sim` 纪律）：
1. **读图（Read Dynamics）**：只基于 MCP 返回的 `dynamics_graph` 确认系统张力与瓶颈，不篡改任何数理结果。
2. **锚境（Anchor Context）**：追问并锁定用户的真实约束条件（比如“你说的创业，目前是缺资金、缺合伙人，还是产品未验证？”）——**没有真实语境，不强行解码**。
3. **取象推演（Analogize）**：将动力学失衡点通过“象”映射到具体语境，输出**三档演进推演（顺势/常规/失控风险）**与**可执行的破局策略**。
4. **立契（Spawn Ticket）**：自动提炼 1~2 个可观测的**近期应期验证点**，写入 SuperAgent Ticket，等待未来复盘。

---

## 四、 两大杀伤力原生机制

### 4.1 跨周期“应期验准” Ticket 状态机（借鉴 DeepSeek SuperAgent）

传统命理 AI 最大的痛点是“一锤子买卖”。引入 SuperAgent 的 **Ticket 机制**后，每次重要推演都有完整的生命周期：

1. **`OPEN`（起局定锚）**：记录用户当时的原始处境、排盘 JSON、核心动力学张力、以及推演出的关键时间窗口。
2. **`TRACKING`（静默守望）**：后台轻量级 `Phase Watcher` 按节气/流月运行。平时保持静默（最小化注意力疲劳），仅当命盘进入推演标注的**相变窗口**时，通过 Outbox 推送一条简短的策略备忘。
3. **`FEEDBACK`（现实回传）**：窗口期过后，系统通过 Web Panel 或对话轻询问用户：“上次推演的某某节点，现实中发生了什么变化？”
4. **`VERIFIED`（复盘归档）**：对比“当初的象数推演”与“现实结果”，自动记录**哪条象-境映射准确、哪条出现了偏差**，更新该用户的个性化校准档案（Calibration Profile）。

### 4.2 自进化 Skill + 轨迹 RL 飞轮（借鉴 Hermes Agent）

Hermes 最迷人的特性是把成功经验沉淀为 Skill 并支持导出 RL 轨迹：
* 当某一类复杂局势（例如“合伙人股权分歧 + 奇门伏吟局”）经过多次 Ticket 验准后，Agent 自动将这套有效的“追问清单 + 取象映射路径”固化为一条 `skills/partner_fuyin_strategy.md`。
* 所有 `VERIFIED` 状态的完整轨迹（`数理图 -> 思考链 -> 推演结论 -> 现实反馈评分`）自动按 ShareGPT / GRPO 格式导出。
* 这套真实世界反馈数据，正好可以作为你本地 **RTX 4090 强化学习微调（RLVR）** 的顶级燃料，让你的原生小模型越用越准、越用越懂人心与局势！

---

## 五、 工程目录结构（Cordis 插件 + MCP 混合架构）

你可以直接复用 TypeScript（对齐 `dsh-superagent-prototype` 的 Cordis 运行时）做外壳调度，用 Python（对齐 `hermes-agent` 与本地 4090 模型生态）做“数”引擎与记忆层：

```text
lixiangshu-agent/
├── harness/                        # SuperAgent 风格外壳 (Node.js / TypeScript / Cordis)
│   ├── plugins/
│   │   ├── source-wechat.ts        # 微信小程序 / 聊天事件源
│   │   ├── source-solar-clock.ts   # 节气/干支相位定时事件源
│   │   ├── router-guard.ts         # 权限与反宿命论安全护栏
│   │   ├── ticket-manager.ts       # 起局 -> 追踪 -> 应期复盘状态机
│   │   └── outbox-panel.ts         # Web 面板与消息回报
│   └── config.yaml                 # Cordis 插件装配清单
├── body/                           # Hermes 风格身体 (Python)
│   ├── mcp_shushu/                 # 【数】100% 确定性排盘 + 动力学图 MCP Server
│   │   ├── bazi.py                 # 真太阳时与四柱大运
│   │   ├── qimen.py                # 奇门九宫天地人神四盘
│   │   └── dynamics_graph.py       # 生克制化 / 刑冲合害图算子
│   ├── memory/                     # 【象】SQLite + FTS5 混合记忆
│   │   ├── archetypes.yaml         # 五行/九星/八门/八神低维原型词典
│   │   └── yicang_index.py         # 索引本地 01易藏-0195部 典籍原文
│   ├── skills/                     # 自进化断局与推演技能库 (Auto-saved)
│   └── trajectories/               # 验准轨迹导出 (对接 4090 RL/SFT)
└── brain/                          # 模型抽象层 (DeepSeek API / 本地 4090 vLLM)
    └── lixiangshu_prompt.md        # 数-象-境四步结构化推演协议
```

---

## 六、 4 周 MVP 落地路线

1. **Week 1（搭“数”引擎 MCP）**：用 Python 实现 `bazi.py` + `qimen.py` + `dynamics_graph.py`，封装成标准 MCP Server，通过单元测试确保排盘与节气交接 100% 准确。
2. **Week 2（搭“象”记忆库 + “理”大脑）**：编写 `archetypes.yaml` 原型字典，用 SQLite FTS5 索引你本地 `01易藏` 核心典籍；接入 DeepSeek API，跑通 `CLI` 端的“排盘 → 图分析 → 原型取象 → 三档推演”闭环。
3. **Week 3（接入 SuperAgent Ticket 与节气时钟）**：上线 `ticket-manager` 与 `source-solar-clock`，实现长期问事工单的创建、节气相变扫描与事后复盘反馈接口。
4. **Week 4（可视化面板与生态打通）**：用轻量 Web Panel 展示“九宫/五行动力学关系图 + Ticket 应期时间轴”，并与你现有的微信小程序及 `hanzi-native-lab` 4090 训练管线打通轨迹导出。
