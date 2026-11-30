# 原生汉字四维表征：书法造字与古籍文言文模型完整开发方案

> **核心立意**：打破现代 LLM 为拼音文字设计的“扁平 1D Token / 像素空间”范式，将数据的最小单元替换为汉字的底层物理与认知原语——**形（IDS 拓扑树）、势（毛笔矢量动力学）、音（历时声韵与发音部位）、义（说文造字本义）**。用同一套底层底座，先在单卡 RTX 4090 上跑通**可延伸、可造字的原生书法模型**，再无缝延展为**挖掘古籍智慧的原生文言文自训练模型**。

---

## 一、 全景架构与硬件资源盘点

### 1.1 系统全景架构

```mermaid
flowchart TB
    subgraph D0["本地与开源数据资产"]
        A1["古籍纯文本语料库 (~2.3GB / 1.4万+部典籍)"]
        A2["小学训诂典籍 (说文/广韵等) & 历代书论典籍"]
        A3["开源字理数据 (CJKVI IDS / MakeMeAHanzi / 广韵上古音)"]
        A4["开源矢量字库 (50~150套 TTF/OTF)"]
    end

    subgraph L1["统一底座：Hanzi-4D 汉字四维基因库"]
        G1["hanzi_4d.sqlite / genome.parquet"]
        G2["形: IDS拓扑树 | 势: 标准笔顺骨架 | 音: 古今声韵 | 义: 说文本义"]
    end

    subgraph P1["阶段一：原生书法造字模型 (StrokeFlow, ~50M)"]
        S1["IDS结构编码器 + 少样本风格编码器"]
        S2["连续笔触动力学解码器 (dx, dy, pressure, tilt, state)"]
        S3["矢量渲染 / fontTools 导出自定义 .ttf/.otf"]
        S4["书论-风格对齐 (联动历代书论)"]
    end

    subgraph P2["阶段二：原生汉字文言文模型 (Hanzi-Native-LM)"]
        M1["Hanzi-4D 门控融合输入层 (复用阶段一字形编码器)"]
        M2["古籍分形数据引擎 (时空锚定 / 经注对齐 / 断句 / 通假还原)"]
        M3["Track A: 200M 纯原生从零预训练 (科研验证)"]
        M4["Track B: 1.5B~3B 外挂 Hanzi-4D Adapter (产品落地)"]
    end

    subgraph APP["生态衔接"]
        E1["古籍断言图与原文核验器"]
        E2["古籍智能体 / 小程序应用"]
    end

    A2 & A3 --> G1
    G1 --> G2
    G2 & A4 --> S1 --> S2 --> S3
    A2 -.书论对齐.-> S4 -.风格控制.-> S2
    G2 --> M1
    S1 -.冻结字形表征.-> M1
    A1 --> M2 --> M3 & M4
    M3 & M4 --> E1 --> E2
```

### 1.2 语料规模与 RTX 4090 (24GB) 算力预算

基于约 2.3 GB、14,000+ 部古籍纯文本（约 6~8 亿汉字）与单卡 RTX 4090 (24GB) 的工程预算如下：

| 阶段 / 任务 | 模型参数量 | 数据规模 | 4090 显存占用 (bf16) | 预计单卡训练耗时 |
| :--- | :--- | :--- | :--- | :--- |
| **底座：四维基因库构建** | 纯规则/解析脚本 | ~20,000 汉字 | CPU 即可（<4GB 内存） | 1~2 小时 |
| **阶段一：书法矢量造字 MVP** | **40M ~ 70M** | 50~150 套字体（~50万字轨迹） | 10 ~ 15 GB | **1 ~ 3 天** |
| **阶段二 Track A：纯原生文言文** | **200M**（从零训） | 2.3 GB 古籍（~7亿字，1.5~2 epochs） | 16 ~ 20 GB（FlashAttn-2） | **4 ~ 6 天** |
| **阶段二 Track B：实用增强底座** | **1.5B ~ 3B**（Adapter/LoRA） | 精选核心典籍 + 分形任务数据 | 18 ~ 22 GB（QLoRA/bf16） | **2 ~ 4 天** |

---

## 二、 统一工程目录结构

通过 `.env` 中的 `GUJI_ROOT` 环境变量只读挂载本地古籍语料库，代码与大体积语料完全分离：

```text
hanzi-native-lab/
├── .env                          # GUJI_ROOT=/path/to/guji_corpus
├── pyproject.toml                # 依赖管理 (torch, flash-attn, fonttools, svgpathtools, pypinyin 等)
├── configs/
│   ├── genome.yaml               # 基因库数据源配置
│   ├── strokeflow_50m.yaml       # 阶段一书法模型超参
│   └── hanzi_lm_200m.yaml        # 阶段二文言文模型超参
├── data/
│   ├── raw_open/                 # 开源 IDS, MakeMeAHanzi, 广韵表, 开源 TTF 字库
│   ├── genome/                   # 编译产物: hanzi_4d.sqlite, vocab_hanzi.json, tensors.pt
│   ├── calligraphy_trajs/        # 逆向物理编译器提取的笔触轨迹 (.parquet / .lmdb)
│   └── guji_fractal/             # 清洗与分形展开后的古籍训练分片 (.bin / .jsonl)
├── src/
│   ├── genome/                   # 模块一：四维基因库构建与解析器
│   │   ├── parse_ids.py          # IDS 树解析与拓扑图构建
│   │   ├── parse_phonology.py    # 中古/上古音与发音部位向量化
│   │   ├── parse_xiaoxue.py      # 从小学类典籍抽取说文本义
│   │   └── build_db.py           # 汇总生成统一基因库与张量缓存
│   ├── calligraphy/              # 模块二：阶段一原生书法造字模型
│   │   ├── ttf_to_traj.py        # 逆向编译器：TTF轮廓 + 笔顺 -> 连续笔触轨迹
│   │   ├── model.py              # IDS编码器 + 少样本风格编码器 + 笔触流匹配/MDN解码器
│   │   ├── train.py              # 4090 训练脚本
│   │   ├── export_ttf.py         # 轨迹 -> SVG -> fontTools 封装标准 .ttf/.otf
│   │   └── shulun_align.py       # 联动历代书论做风格文本对齐
│   ├── lm/                       # 模块三：阶段二原生汉字文言文模型
│   │   ├── fractal_data.py       # 古籍清洗、繁简保真与四类分形任务生成
│   │   ├── hanzi_4d_embed.py     # 核心：Hanzi-4D 门控融合输入层
│   │   ├── model.py              # 原生汉字 Transformer (RoPE + GQA + SwiGLU)
│   │   ├── train_pretrain.py     # Track A 从零预训练
│   │   └── train_adapter.py      # Track B 外挂开源 1.5B/3B 底座微调
│   └── eval/                     # 模块四：对照实验与评测套件
│       ├── eval_calligraphy.py   # 少样本造字结构完整度 & 风格一致性
│       └── eval_guji.py          # 生僻字零样本推理 / 断句 F1 / 通假字还原
└── scripts/                      # 一键启动脚本
```

---

## 三、 模块一（底座）：构建“汉字四维基因库（Hanzi-4D Genome）”

目标是覆盖约 **20,000 个汉字**（含《通用规范汉字表》全部 8105 字 + 古籍高频繁体/异体字），为每个字建立四维结构化表征。

### 3.1 数据源与采集清单

| 维度 | 开源 / 本地数据源 | 提取特征 |
| :--- | :--- | :--- |
| **形（拓扑构件）** | [cjkvi-ids](https://github.com/cjkvi/cjkvi-ids) | 递归分解为树结构（如 `休 -> (⿰, 亻, 木)`），共 12 种空间关系符（左右、上下、包围等）+ ~600 个原子构件 |
| **势（标准骨架）** | [MakeMeAHanzi](https://github.com/skishore/makemeahanzi) | 9,000+ 汉字的标准 SVG 轮廓与带笔顺的中轴线点集 `medians` |
| **音（历时音韵）** | 开源《广韵》反切/中古音表（如 `rime-middle-chinese` / `ytenx` 韵典）+ 上古音拟音表 | 现代声韵调 + 中古声母（三十六字母）、韵摄、等呼、声调 + 发音部位物理向量（唇、舌、齿、牙、喉、清/浊） |
| **义（字源本义）** | 本地古籍库·小学部（《说文解字》《尔雅》等） | 正则 + 规则解析词条：部首归属、六书标签（象形/指事/会意/形声）、本义释文 |

### 3.2 单字基因 Schema（`hanzi_4d.sqlite`）

```json
{
  "char": "休",
  "unicode": "U+4F11",
  "ids_seq": "⿰亻木",
  "ids_tree": {
    "op": "⿰",
    "children": [{"atom": "亻", "role": "semantic"}, {"atom": "木", "role": "semantic"}]
  },
  "phonology": {
    "modern": {"initial": "x", "final": "iu", "tone": 1},
    "middle": {"shengmu": "晓", "yunbu": "尤", "deng": 3, "shengdiao": "平"},
    "articulation_vec": [0.0, 0.0, 0.0, 0.2, 0.9, 0.0]
  },
  "etymology": {
    "radical": "人",
    "liushu": "会意",
    "shuowen": "息止也。从人依木。"
  },
  "stroke_count": 6,
  "has_medians": true
}
```

> **繁简策略（至关重要）**：古籍与造字模型不应一刀切转为简体。简体合并了大量字源完全不同的字（如“後/后”、“發/髮/发”、“乾/幹/干”），会破坏四维基因的一致性。基因库以**传承正体（繁体）为主键**，同时维护 `simp <-> trad` 双向映射表。

---

## 四、 模块二（阶段一）：4090 原生书法造字模型（StrokeFlow）

### 4.1 为什么用“笔触轨迹”而不是“像素 Diffusion”？
像素模型是在 2D 网格里猜黑点，面对生僻字或新造字时缺乏结构约束；将最小单元切换为**毛笔笔尖的连续动力学序列**后：
* **结构由 IDS 强约束**：模型按构件树和笔顺一笔一笔写，不缺笔画、不变鬼画符。
* **风格与结构彻底解耦**：更换风格潜向量，同一棵 IDS 树就能自动长出全新自定义字体。
* **原生矢量输出**：直接导出 `.svg` 和可安装的 `.ttf / .otf` 字体，无限放大不失真。

### 4.2 逆向物理编译器（`ttf_to_traj.py`）
1. 收集 **50~150 套开源/免费商用中文字体**（涵盖楷、行、隶、魏碑、瘦金、宋体、手写体、碑帖复刻体）。
2. 对每个字，用 `fontTools` 提取标准矢量轮廓并光栅化为 256×256 二值图。
3. 使用 **Skeletonization（中轴骨架提取）+ 距离变换（Distance Transform）**，结合 MakeMeAHanzi 的标准笔顺 `medians` 做动态时间规整（DTW）对齐。
4. 输出归一化笔触轨迹张量 $T \in \mathbb{R}^{L \times 6}$：
   $$t_i = (\Delta x_i, \Delta y_i, w_i, \cos\theta_i, \sin\theta_i, s_i)$$
   其中 $(\Delta x, \Delta y)$ 为步进位移，$w$ 为当前笔锋半径（对应毛笔提按力度），$(\cos\theta, \sin\theta)$ 为笔锋行进切向角，$s \in \{\text{行笔}, \text{提笔换笔}, \text{结束}\}$ 为落笔状态。

### 4.3 网络架构设计（~50M 参数，4090 黄金尺寸）

1. **Content Encoder（结构编码器，~12M）**
   * 输入：目标字的 **IDS 序列 + 原子构件 Embedding**，以及标准骨架位置编码。
   * 结构：4 层 Transformer Encoder（`d_model=384`），输出字形拓扑条件序列 $H_{\text{content}}$。
2. **Few-Shot Style Encoder（少样本风格编码器，~15M）**
   * 输入：目标字体的 $K$ 个参考字（$K = 8 \sim 16$，图像或轨迹）。
   * 结构：轻量级 ConvNeXt-Tiny / ResNet-18 提取单字特征 → Cross-Attention Pooling 聚合为全局 **256 维风格潜向量 $z_{\text{style}}$**。
   * 约束：加入 **Style Contrastive Loss（对比学习损失）**，强迫同一字体的不同字在潜空间聚簇、不同字体的同一字分离，实现“形风解耦”。
3. **Stroke-Trajectory Decoder（笔触动力学解码器，~25M）**
   * 结构：6 层 Causal Transformer Decoder（`d_model=512`，AdaLN 注入 $z_{\text{style}}$，Cross-Attention 读取 $H_{\text{content}}$）。
   * 输出头：**20-component Mixture Density Network (MDN)** 预测连续的 $(\Delta x, \Delta y, w, \cos\theta, \sin\theta)$ 分布 + Cross-Entropy 预测落笔状态 $s$。

### 4.4 三大核心玩法与导出闭环
* **少样本延伸整套字库**：用户手写或从古碑截取 15 个包含基础笔画与常见偏旁的字 → 提取 $z_{\text{style}}$ → 批量推理全部 7,000~20,000 字。
* **自定义新字体创造（潜空间杂交 + 书论控风）**：
  * 潜空间插值：$z_{\text{new}} = \alpha z_{\text{颜体}} + \beta z_{\text{瘦金体}} + \gamma z_{\text{汉隶}}$。
  * 书论对齐：结合历代书论典籍抽取高频审美维度（瘦硬/丰腴、方折/圆转、连绵/断续、欹侧/端庄），训练轻量 `Text-to-Style` 映射器，实现“以书论调字风”。
* **一键生成 `.ttf` 字体文件（`export_ttf.py`）**：
  通过变宽笔触包络线算法将轨迹转为闭合贝塞尔曲线（SVG Path），再用 `fontTools.fontBuilder` 封装为标准 `.ttf` 文件。

---

## 五、 模块三（阶段二）：原生汉字四维文言文模型（Hanzi-Native-LM）

将**同一套汉字四维基因库**与**阶段一训练好的 Content/Glyph 编码器**直接接入语言模型，开启古籍自训练。

### 5.1 核心架构：Hanzi-4D 门控融合输入层

采用**纯单字原生词表**（约 20,000 汉字 + 标点 + 元控制符），每个输入汉字 $c$ 的向量由四个原生通道动态门控融合：

```python
class Hanzi4DEmbedding(nn.Module):
    def __init__(self, vocab_size, d_model, ids_dim=256, phon_dim=64, glyph_dim=256):
        super().__init__()
        self.id_embed = nn.Embedding(vocab_size, d_model)          # 1. 传统语境统计通道
        self.ids_proj = nn.Linear(ids_dim, d_model)                # 2. 形：IDS拓扑树编码
        self.phon_proj = nn.Linear(phon_dim, d_model)              # 3. 音：古今音韵+发音部位
        self.glyph_proj = nn.Linear(glyph_dim, d_model)            # 4. 势：阶段一冻结字形表征
        # 门控网络：让模型根据上下文决定此刻更依赖字形、古音还是语境
        self.gate = nn.Linear(d_model * 4, 4)

    def forward(self, char_ids, ids_feats, phon_feats, glyph_feats):
        e_id = self.id_embed(char_ids)
        e_ids = self.ids_proj(ids_feats)
        e_phon = self.phon_proj(phon_feats)
        e_glyph = self.glyph_proj(glyph_feats)

        gates = torch.softmax(self.gate(torch.cat([e_id, e_ids, e_phon, e_glyph], dim=-1)), dim=-1)
        return (
            gates[..., 0:1] * e_id
            + gates[..., 1:2] * e_ids
            + gates[..., 2:3] * e_phon
            + gates[..., 3:4] * e_glyph
        )
```

### 5.2 古籍语料的“分形数据工程”

1. **高纯度清洗（`fractal_data.py`）**：统一 UTF-8 编码、剔除现代录入噪声、基于 MinHash 做篇章级去重（重点消除多版本佛藏重复经典），预计沉淀 **1.2~1.6 GB（约 4~5 亿字）高纯度古籍**。
2. **四类“分形展开”自监督样本构造**：
   * **分形 1 · 时空演化锚定**：每段注入控制头 `<|era:先秦|><|cat:子藏-诸子|><|book:庄子|>`，学习词义随朝代漂移。
   * **分形 2 · 经-传-注-疏纵轴展开**：将经文与历代注疏对齐为 `[原文] -> [汉注] -> [宋注] -> [差异辨析]` 演化序列。
   * **分形 3 · 无标点断句与韵律还原**：随机剥离 30% 标点训练断句；结合诗话、词话与全唐诗/全宋词构造平仄押韵任务，强制激活音韵通道。
   * **分形 4 · 小学字理与通假掩码**：利用《说文》与小学典籍，构造“上下文 + 古音提示 → 推理生僻字偏旁构造”任务。

### 5.3 4090 双轨训练策略

| 维度 | Track A：纯原生科研验证轨（推荐先跑） | Track B：实用产品落地轨 |
| :--- | :--- | :--- |
| **模型底座** | 从零初始化 **200M Transformer**（16 层, `d_model=1024`, 16 heads / 4 KV-heads GQA, RoPE, SwiGLU, SeqLen=2048） | 开源 **Qwen2.5-1.5B / 3B**，外挂残差式 `Hanzi-4D Adapter`（保留原词表，对单字叠加四维残差） |
| **训练精度与优化** | `bf16` + `FlashAttention-2` + `AdamW (lr=3e-4, cosine)` + 梯度累积（有效 Batch = 256K tokens） | `bf16` LoRA (`r=64`) + `Hanzi-4D Adapter` 全参训练（`lr=1e-4`） |
| **4090 耗时** | 约 **4 ~ 6 天**（跑完约 8~10 亿 tokens） | 约 **2 ~ 4 天** |
| **核心产出** | 验证“换最小单元”在极小参数下的古籍断句、训诂、文言续写与生僻字推理涌现 | 兼具现代交互与原生汉字深度的古籍引擎，无缝接入断言图与智能体应用 |

---

## 六、 科学验证与对照实验设计

### 6.1 阶段一（书法模型）评测指标
1. **结构完整率（IDS Fidelity）**：200 个未见生僻字 + 20 个新造会意字的笔画完整度与空间拓扑准确度。
2. **少样本风格迁移度**：仅给 10 个未见字体样本字，评测生成字与真实字体的风格相似度（FID / LPIPS + 盲测）。
3. **字体可用性**：端到端导出 `.ttf` 并在操作系统/浏览器中正常排版渲染。

### 6.2 阶段二（文言文模型）对照评测（Control vs Experiment）
在完全相同的 200M 参数量与训练步数下，对比 **Baseline（标准 BPE + 普通 Embedding）** 与 **Ours（纯单字词表 + Hanzi-4D 门控融合层）**：
1. **低频/生僻字困惑度（Rare-Char PPL）**：语料出现 `< 5` 次的冷僻字预测 Loss。
2. **无标点古籍断句 F1**：5 部留出盲测古籍篇章的自动断句准确率。
3. **通假字与异体字还原准确率**：检验音韵与字形通道的实际增益。
4. **原文核验零幻觉率**：接入古籍原文核验器检验引文准确度。

---

## 七、 10 周单人 + 单卡 4090 实战排期

```mermaid
flowchart LR
    W1["Week 1-2<br/>底座：建 Hanzi-4D 基因库<br/>清洗古籍语料"] --> W2["Week 3-5<br/>阶段一：StrokeFlow 书法模型<br/>跑通少样本造字 & TTF导出"]
    W2 --> W3["Week 6-8<br/>阶段二：200M 原生文言文<br/>对照组 vs 实验组自训练"]
    W3 --> W4["Week 9-10<br/>Track B 实用化 &<br/>接入断言图与应用生态"]
```

* **Week 1-2（底座筑基）**：拉取开源 IDS / MakeMeAHanzi /《广韵》表，解析本地小学典籍编译 `hanzi_4d.sqlite`；完成古籍去重清洗与时空标签提取。
* **Week 3-5（阶段一闭环）**：收集 50+ 套开源字体，跑通 `ttf_to_traj.py` 逆向编译器；在 4090 上训练 50M `StrokeFlow` 模型并导出第一套 AI 原生自定义 `.ttf` 字体。
* **Week 6-8（阶段二验证）**：构造四类古籍分形训练集；在 4090 上完成 200M Baseline 与 Hanzi-4D 对照预训练并产出评测报告。
* **Week 9-10（融合落地）**：跑通 Track B（1.5B/3B + Hanzi-4D Adapter），对接古籍断言图与上层应用。
