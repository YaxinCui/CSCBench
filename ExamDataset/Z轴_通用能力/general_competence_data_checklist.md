# Z轴：通用能力评测数据收集清单 (General Competence Data Collection Checklist)

本清单旨在收集 **跨品种通用** 的行业知识与方法论数据，构建 CSCBench 的 Z 轴评测集。
核心策略是利用 **顶级课程、权威教材与职业认证资料**，确保评测维度的专业性与体系化。

This checklist targets **general domain knowledge** (SCM, Finance, Trade) derived from **top-tier courses and textbooks**, forming the Z-axis of CSCBench.

---

## 1. 供应链管理通识 (Supply Chain Management - SCM)

| 课程/教材名称 (Course/Book) | 来源/机构 (Source) | 核心内容 (Content) | 对应能力层级 (Level) | 说明与题型转化 (Conversion) |
| :--- | :--- | :--- | :--- | :--- |
| **MITx MicroMasters in SCM**<br>(CTL.SC0x - SC4x) | MIT / edX | 供应链分析、设计、动力学<br>(Inventory, Network Design, Dynamics) | **L2/L3/L4** | 利用课程中的 Practice Problems 设计库存计算题（EOQ, Safety Stock）；利用 Case Studies 设计网络优化与牛鞭效应推理题。 |
| **APICS CPIM Exam Content Manual**<br>(Part 1 & 2) | ASCM (APICS) | 计划、排程、执行<br>(Planning, Scheduling, Execution) | **L1/L2** | 供应链领域的“字典”。利用其术语表做定义题；利用 MRP (物料需求计划) 逻辑做单步计算题。 |
| **SCOR Model (Reference Model)**<br>(Version 12.0+) | ASCM | 流程标准框架<br>(Plan, Source, Make, Deliver, Return) | **L1/L3** | 抽取 Level 1-3 的流程定义做匹配题；利用 KPI 指标体系（如 Perfect Order Fulfillment）做绩效分析题。 |
| **Operations Management**<br>(Textbook by Heizer/Render) | MBA 教材 | 运营管理基础<br>(Forecasting, Quality, Capacity) | **L2** | 利用书中的课后习题（如移动平均预测、产能利用率计算）生成基础计算评测题。 |

## 2. 大宗商品交易与金融 (Commodity Trading & Finance)

| 课程/教材名称 (Course/Book) | 来源/机构 (Source) | 核心内容 (Content) | 对应能力层级 (Level) | 说明与题型转化 (Conversion) |
| :--- | :--- | :--- | :--- | :--- |
| **CFI - Commodities Fundamentals**<br>& Derivatives Courses | CFI (Corporate Finance Inst.) | 现货/期货基础、基差交易<br>(Spot/Futures, Basis, Hedging) | **L1/L2** | 利用课程讲义中的 payoff diagrams 设计期权盈亏判断题；利用基差交易案例设计套保方向选择题。 |
| **Options, Futures, and Other Derivatives**<br>(John C. Hull) | 经典教材 | 金融工程原理<br>(Pricing, Greeks, Arbitrage) | **L2/L3** | 抽取“持有成本理论”(Cost of Carry) 章节设计期货理论定价题；利用无套利均衡逻辑设计跨期套利推理题。 |
| **CFA Level I/II (Alternative Investments)** | CFA Institute | 大宗商品指数、展期收益<br>(Indices, Roll Yield, Contango/Backwardation) | **L1/L3** | 利用考纲中的定义（如 Contango vs Backwardation）设计概念辨析题；设计关于展期收益（Positive/Negative Roll Yield）的计算逻辑题。 |
| **Energy & Commodity Trading Risk Management** | 行业白皮书 / 培训 | 市场风险、信用风险<br>(VaR, Credit Risk) | **L3/L4** | 收集关于 VaR (Value at Risk) 的计算案例，设计风险度量题；设计面对极端波动时的追加保证金（Margin Call）应对策略题。 |

## 3. 国际贸易与合规 (International Trade & Compliance)

| 课程/教材名称 (Course/Book) | 来源/机构 (Source) | 核心内容 (Content) | 对应能力层级 (Level) | 说明与题型转化 (Conversion) |
| :--- | :--- | :--- | :--- | :--- |
| **Incoterms® 2020 Rules** | ICC (国际商会) | 贸易术语权责划分<br>(FOB, CIF, DAP, EXW) | **L1/L3** | 设计场景题：货物在装运港越过船舷后损坏，在 FOB 和 CIF 下分别由谁承担？考查责任转移点。 |
| **UCP 600 & ISBP 745** | ICC / 银行培训 | 信用证操作实务<br>(Letter of Credit, Discrepancies) | **L2/L3** | 提供一组有瑕疵的单据（如提单日期晚于信用证规定），让模型判断银行是否应当拒付（Discrepancy check）。 |
| **海关报关实务与商品归类** | 各国海关培训 | HS 编码、关税计算<br>(HS Code, Tariff Calculation) | **L2** | 给出商品描述，让模型判断归类逻辑（粗颗粒度）；或计算含关税、增值税的进口完税价格。 |

## 4. 宏观、运筹与数据分析 (Macro, OR & Analytics)

| 课程/教材名称 (Course/Book) | 来源/机构 (Source) | 核心内容 (Content) | 对应能力层级 (Level) | 说明与题型转化 (Conversion) |
| :--- | :--- | :--- | :--- | :--- |
| **Macroeconomics**<br>(e.g., MRUniversity / Mankiw) | 公开课 / 教材 | 汇率、通胀、利率传导<br>(Exchange Rates, Inflation, Monetary Policy) | **L3** | 设计宏观传导链条题：美联储加息 → 美元指数走强 → 大宗商品（美元计价）价格压力。 |
| **Supply Chain Analytics**<br>(MIT SC0x / Python Tutorials) | 在线课程 | 预测算法、优化模型<br>(Forecasting, Linear Programming) | **L2/L3** | 给出简化的运输问题（Transportation Problem）成本矩阵，让模型描述求解思路或计算最小成本路径。 |
| **Introduction to Operations Research** | 教材 | 运筹学基础<br>(Optimization, Simulation) | **L3** | 考查对不同优化方法（线性规划 vs 模拟）适用场景的判断。 |

---

### 收集执行建议 (Action Plan)

1.  **优先获取**：MIT MicroMasters 的公开习题集（edX 有存档）和 APICS CPIM 的术语表，这是性价比最高的数据。
2.  **课程大纲**：下载上述课程的 Syllabus，作为 Z 轴知识点覆盖率的检查清单（Checklist）。
3.  **多模态转化**：部分课程包含图表（如 Hull 的期权盈亏图、Incoterms 的责任划分图），可专门用于构建多模态评测题。

