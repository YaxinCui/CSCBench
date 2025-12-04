# CSCBench

## 简介 (Introduction)

CSCBench 是首个大宗商品供应链大模型综合评测基准（Commodity Supply Chain Benchmark），旨在全方位评估大语言模型在**多品类行业知识**、**复杂物流推理**、**金融风控决策**及**市场动态分析**等关键领域的专业能力。

作为垂直领域的专用评测集，CSCBench 填补了通用大模型在大宗商品贸易、物流供应链与衍生品金融交叉领域的评测空白，致力于推动 AI 技术在实体产业与大宗商品金融领域的深入应用与标准化评估。

## 评测集建设思路 (Evaluation Set Construction Strategy)

为了确保评测的全面性、深度与专业度，CSCBench 采用独创的 **"3D" 立体评测架构**：

### 1. X轴 - 品类维度 (Categories)
基于 **S&P GSCI (标普高盛商品指数)** 国际标准，并结合区域特色进行覆盖：
*   **能源 (Energy):** 原油 (WTI/Brent)、天然气、成品油。
*   **工业金属 (Industrial Metals):** 铜、铝、锌、镍 (LME/SHFE)。
*   **农产品 (Agriculture):** 豆类 (大豆/豆粕/豆油)、谷物 (玉米/小麦)。
*   **其他:** 贵金属、黑色金属 (铁矿石/螺纹钢)、新能源材料 (碳酸锂)。

### 2. Y轴 - 环节维度 (Supply Chain Stages)
结合 **SCOR (供应链运作参考模型)** 与全球顶尖 **行业职业资格认证** 体系，实现全生命周期覆盖：
*   **计划与研判 (Plan):** 对应 **CSCP** (注册供应链专业人士)、**SCMP** (供应链管理专家)、**ASCMP** (助理供应链管理专家)、**供应链管理师**、**CFA** (特许金融分析师)。
*   **采购与寻源 (Source):** 对应 **CIPS** (英国皇家采购与供应学会)、**CPSM** (注册供应管理专业人士)、**CPPM** (注册职业采购经理)。
*   **生产与加工 (Make):** 对应 **APICS CPIM** (生产库存管理认证)。
*   **物流与交付 (Deliver):** 对应 **CILT** (国际物流与运输学会) / **APICS CLTD** (物流运输与配送认证)。
*   **贸易与金融 (Enable/Return):** 对应 **期货从业资格**、**FRM** (金融风险管理师)、**CDCS** (跟单信用证)。

### 3. Z轴 - 能力维度 (Cognitive Capabilities)
构建“金字塔型”能力评估模型：
*   **L1 知识与规则 (Knowledge):** 考察术语解释、合约规则记忆、行业标准查询。（数据来源：交易所手册、百科）
*   **L2 分析与计算 (Reasoning):** 考察数值推理、产业链传导分析、套利计算。（数据来源：从业资格真题、量化模型）
*   **L3 决策与博弈 (Decision Making):** 考察动态风控、突发事件应对、不完备信息下的决策。（数据来源：研报复盘、历史极端行情 Case Study）
### 4. "1+2" 核心代表性样本 (Core Representative Sample)
为了在有限的样本中覆盖最大的评估维度差异性，我们确立了 **"1+2"** 核心品类策略：

*   **1个主要品类：铁矿石 (Iron Ore) —— 宏观代理 (Macro Proxy)**
    *   **角色**: 宏观分析师 & CRO。
    *   **核心逻辑**: 作为“开放系统”样本，考察宏观传导（美联储政策 -> 大宗商品价格）、系统性风险（钢厂利润传导）及基差风险。
*   **2个次要品类：大豆 + 物流 (Soybeans + Logistics) —— 精准闭环 (Precision Loop)**
    *   **角色**: 垂直专家 & 精算师。
    *   **核心逻辑**: 作为“闭环系统”样本，考察全生命周期计算（压榨利润、进口完税成本）、季节性市场归因及基差交易实战。

## 评测集建设进度 (Evaluation Set Construction Progress)

| 纬度 (Dimension) | 纬度子项 (Dimension Sub-item) | 可采取数据来源 (Potential Data Source) | 是否完成数据采集 (Data Collection Completed?) |
| :--- | :--- | :--- | :--- |
| **X轴 - 品类 (1+2核心)** | **黑色金属 - 铁矿石 (Iron Ore)** | SGX TSI 指数, 普氏能源资讯, 钢联数据 (Mysteel) | 🔄 进行中 (宏观/价差逻辑构建中) |
| **X轴 - 品类 (1+2核心)** | **农产品 - 大豆 (Soybean)** | 大连商品交易所 (DCE) 交易指南、期货合约手册 | ✅ 是 (已完成 MVP 构建，已转 JSONL) |
| **X轴 - 品类 (1+2核心)** | **物流 - 干散货 (Dry Bulk Logistics)** | 波罗的海交易所 (Baltic Exchange), USDA 运费数据 | 🔄 进行中 (成本模型构建中) |
| **X轴 - 品类** | **农产品 - 谷物 (Corn, Wheat)** | CBOT (芝加哥期货交易所) 手册, USDA 报告 | ❌ 否 (计划中) |
| **X轴 - 品类** | **农产品 - 软商品 (Sugar, Cotton, Coffee)** | ICE (洲际交易所) 手册, 行业协会数据 | ❌ 否 (计划中) |
| **X轴 - 品类** | **能源 - 原油 (Crude Oil: WTI/Brent)** | Kaggle (WTI/Brent 历史数据), CME 芝商所产品手册 | ❌ 否 (计划中) |
| **X轴 - 品类** | **能源 - 天然气 (Natural Gas)** | NYMEX (纽约商交所) 手册, EIA 数据 | ❌ 否 (计划中) |
| **X轴 - 品类** | **能源 - 成品油 (Petroleum Products)** | 交易所手册 (Heating Oil, Gasoil), 普氏能源资讯 | ❌ 否 (计划中) |
| **X轴 - 品类** | **工业金属 - 铜 (Copper)** | Kaggle (LME 价格数据), LME 伦敦金交所手册 | ❌ 否 (计划中) |
| **X轴 - 品类** | **工业金属 - 其他 (Al, Zn, Ni, Pb)** | LME/SHFE (上期所) 手册, 行业供需报告 | ❌ 否 (计划中) |
| **X轴 - 品类** | **贵金属 (Gold, Silver)** | COMEX/LBMA 手册, 央行储备数据 | ❌ 否 (计划中) |
| **X轴 - 品类** | **畜牧 (Live Cattle, Lean Hogs)** | CME 交易所手册, USDA 报告 | ❌ 否 (计划中) |
| **Y轴 - 环节** | **计划与研判 (Plan)** | CSCP, SCMP/ASCMP, 供应链管理师, CFA (另类投资) | ❌ 否 (计划中) |
| **Y轴 - 环节** | **采购与寻源 (Source)** | CIPS, CPSM, CPPM (注册职业采购经理) 考试 | ❌ 否 (计划中) |
| **Y轴 - 环节** | **生产与加工 (Make)** | APICS CPIM V7.0 Learning System 官方配套题库 | ✅ 是 (PDF已采集，OCR处理中，已生成基础集) |
| **Y轴 - 环节** | **物流与交付 (Deliver)** | CILT (国际物流与运输学会) / APICS CLTD | ❌ 否 (计划中) |
| **Y轴 - 环节** | **贸易与金融 (Enable/Return)** | 期货从业资格 / CDCS (跟单信用证) | ❌ 否 (计划中) |
| **Y轴 - 环节** | **风控与合规 (Risk & Compliance)** | FRM (金融风险管理师) / 交易所规则 | ❌ 否 (计划中) |
| **Z轴 - 能力** | **L1 知识 - 术语与规则 (Knowledge)** | 交易所手册, 行业百科, 监管法规 | ✅ 是 (大豆MVP/CPIM已覆盖部分) |
| **Z轴 - 能力** | **L2 推理 - 逻辑与计算 (Reasoning)** | 从业资格真题 (计算题), 供需平衡表推演 | ✅ 是 (CPIM/大豆Part2已覆盖部分) |
| **Z轴 - 能力** | **L3 决策 - 突发事件模拟 (Decision)** | GDELT 事件数据库, 路透社 (Reuters) 历史新闻 | ❌ 否 (计划中) |
| **Z轴 - 能力** | **L3 决策 - 研报反向工程 (Decision)** | 顶级投行研报 (高盛/嘉吉), USDA WASDE 报告 | ❌ 否 (计划中) |
