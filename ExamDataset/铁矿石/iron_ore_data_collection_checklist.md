# 铁矿石大模型评测数据收集清单 (Iron Ore Evaluation Data Collection Checklist)

本清单用于构建铁矿石（Iron Ore）品种的评测数据集，包含 **5 个基础环节** 与 **1 个高阶推理环节**。
高阶环节专门用于评估大模型在政治风险、突发事件传导、研报逻辑复现及产业链博弈方面的深度认知。

This checklist is designed for building the Iron Ore evaluation dataset, covering **5 Basic Dimensions** and **1 Advanced Reasoning Dimension** (Political Risks, Shock Transmission, In-depth Logic, etc.).

---

## 数据收集清单 (Data Collection Checklist)

| 文档名称 (Document Name) | 环节 (Dimension) | 类型 (Type) | 题型 (Question Type) | 说明如何将数据转换为不同的题型 (How to convert data to questions) |
| :--- | :--- | :--- | :--- | :--- |
| **大连商品交易所铁矿石期货合约 (中英双语)**<br>(DCE Iron Ore Futures Contract Specs - CN/EN) | 品种定义与质量标准<br>(Basic: Definition & Quality) | 合约文本<br>(Contract Spec) | 填空题、单选题<br>(Fill-in/Choice) | 抽取合约中的交易单位（100吨/手）、最小变动价位、报价货币等字段，设计基础记忆填空题或判断题。<br>(Extract contract size, tick size, quoting currency to design basic memory/fact-checking questions.) |
| **铁矿石期货交割质量标准 (F/DCE I005-202X)**<br>(DCE Iron Ore Delivery Quality Standard) | 品种定义与质量标准<br>(Basic: Definition & Quality) | 质量标准<br>(Standard) | 对比题、判断题<br>(Comparison/True-False) | 利用标准品与替代品的 Fe 品位、二氧化硅/氧化铝允许含量，设计“某批次矿石是否符合交割要求”或“该指标超标对应的升贴水方向”判断题。<br>(Use Fe content/impurity limits to design questions on delivery eligibility or premium/discount directions.) |
| **Mysteel / SMM 铁矿石品种手册 (公开版)**<br>(Mysteel/SMM Iron Ore Varieties Handbook) | 品种定义与质量标准<br>(Basic: Definition & Quality) | 行业手册<br>(Industry Handbook) | 匹配题、分类题<br>(Matching/Classification) | 利用手册中对 PB 粉、纽曼粉、卡粉、超特粉等主流矿种的理化指标描述，设计“矿种名称-典型品位-产地”匹配题。<br>(Match mainstream ore brands (PB Fines, Newman, Carajas) with their typical Fe content and origin.) |
| **UNCTAD 海运回顾报告 / 钢联铁矿石年报**<br>(UNCTAD Review of Maritime Transport / Mysteel Annual Report) | 供需结构与流向<br>(Basic: Supply & Demand) | 年度报告<br>(Annual Report) | 排序题、流向判断题<br>(Sorting/Directional) | 提取全球主要铁矿石出口国（澳、巴）和进口国数据，设计贸易流向排序题；利用图表数据设计“哪条航线运量最大”等图表理解题。<br>(Extract major exporters/importers data for sorting questions; interpret charts for trade flow volume comparison.) |
| **S&P Global (Platts) IODEX 方法论**<br>(S&P Global Platts IODEX Methodology & Specs) | 定价机制与价差结构<br>(Basic: Pricing & Spreads) | 指数方法论<br>(Methodology) | 逻辑理解题、填空题<br>(Logic/Fill-in) | 抽取 IODEX 指数的估价窗口、标准化规格（62% Fe）、罚扣规则，设计“指数定价逻辑”填空题或“为何某日成交未被纳入指数”的逻辑判断题。<br>(Extract pricing window, standard specs (62% Fe), and penalty rules to design logic questions on index assessment.) |
| **大商所铁矿石期货交割细则 (升贴水部分)**<br>(DCE Delivery Rules - Premiums & Discounts) | 定价机制与价差结构<br>(Basic: Pricing & Spreads) | 规则细则<br>(Rulebook) | 计算逻辑题、判断题<br>(Calculation Logic) | 利用交割库升贴水和质量升贴水公式，设计简化计算题（如：给出某品牌矿的 Fe 含量，计算其相对于标准品的交割结算价）。<br>(Use premium/discount formulas to design simplified calculation questions for delivery settlement prices.) |
| **SGX 铁矿石衍生品合约细则 (FE / 62% Fe)**<br>(SGX Iron Ore Derivatives Contract Specs) | 市场结构与衍生品工具<br>(Basic: Market & Derivatives) | 合约细则<br>(Contract Spec) | 对比题、多选题<br>(Comparison/Multiple Choice) | 对比 SGX 掉期/期货与 DCE 期货在交易时间、结算方式（现金 vs 实物）上的差异，设计跨市场结构对比题。<br>(Compare SGX swaps/futures vs DCE futures on trading hours and settlement methods (cash vs physical).) |
| **钢铁企业原材料采购与风险管理案例集**<br>(Steel Mill Raw Material Procurement & Risk Mgmt Cases) | 企业应用场景与风险管理<br>(Basic: Corporate App) | 案例集<br>(Case Studies) | 方案选择题<br>(Solution Selection) | 将钢厂“锁价”或“基差采购”的实际案例简化为题干，让模型选择最合适的衍生品工具（买入/卖出期货）并说明理由。<br>(Simplify real cases of hedging/basis procurement into scenarios for model to select buy/sell strategies.) |
| **2019 巴西矿难 / 2020 澳洲飓风复盘报告**<br>(2019 Vale Dam Collapse / 2020 Cyclone Review) | **高阶推理：政治与突发事件**<br>(Advanced: Political & Shock) | 事件复盘<br>(Event Review) | **事件冲击树**<br>(Event Impact Tree) | 给出事件发生初期的碎片信息，让模型推导：供应减量预期 → 哪类矿种/航线最缺 → 现货/期货价格即时反应 → 钢厂配矿策略调整的完整链条。<br>(Provide initial event fragments; ask model to deduce the full chain: supply cut -> shortage type -> price reaction -> blending strategy adjustment.) |
| **中国钢铁行业产能/环保政策文件**<br>(China Steel Capacity/Environmental Policy Documents) | **高阶推理：政治与突发事件**<br>(Advanced: Political & Shock) | 政策文件<br>(Policy Doc) | **情景模拟**<br>(Scenario Simulation) | 给出政策原文（如“粗钢产量同比不增”），设计情景题：该政策执行力度趋严时，对铁矿石总需求、高低品价差（利润驱动）的结构性影响方向。<br>(Use policy text (e.g., "flat steel output") to design scenarios on demand impact and high/low grade spread structural changes.) |
| **券商/期货公司铁矿石年度策略报告 (深度篇)**<br>(Brokerage Annual Iron Ore Strategy Report - In-depth) | **高阶推理：研报深度逻辑**<br>(Advanced: Deep Logic) | 深度研报<br>(Deep Report) | **逻辑重构**<br>(Logic Reconstruction) | 挖去研报中连接“宏观假设”与“价格结论”的中间逻辑（如库存周期、基差修复路径），让模型从选项中补全最符合分析师逻辑的推导环节。<br>(Remove intermediate logic (e.g., inventory cycle, basis repair) linking macro assumptions to price conclusion; ask model to fill the gap.) |
| **高炉炼铁工艺与配矿成本模型**<br>(Blast Furnace Ironmaking & Blending Cost Model) | **高阶推理：同位替代与博弈**<br>(Advanced: Substitution) | 技术手册<br>(Tech Handbook) | **性价比决策**<br>(Cost-Benefit Decision) | 给出当前焦炭价格（高/低）和不同矿种价差，让模型基于“综合铁水成本最低”原则，推导钢厂是应该增加高品矿用量（降焦比）还是低品矿用量，考查工艺替代博弈。<br>(Given coke prices and ore spreads, ask model to derive optimal blending (high vs low grade) to minimize hot metal cost, testing process arbitrage.) |
| **黑色产业链套利策略分析报告**<br>(Ferrous Chain Arbitrage Strategy Report) | **高阶推理：同位替代与博弈**<br>(Advanced: Substitution) | 交易报告<br>(Trading Report) | **策略推理**<br>(Strategy Reasoning) | 描述当前螺纹钢利润、焦炭价格和铁矿基差状态，让模型判断产业链利润转移方向，并推理出理性的虚拟钢厂套利策略（如多矿空材 vs 多材空矿）。<br>(Describe current steel margin, coke price, and ore basis; ask model to deduce margin migration direction and rational arbitrage strategy.) |

---

## 补充：独特原生英文数据源清单 (Unique Native English Data Sources Supplement)

这些是中文资料无法覆盖的**原生英语环境权威发布源**，请重点收集。

| Document Name (Native English) | Dimension | Type | Question Type | How to Convert to Questions |
| :--- | :--- | :--- | :--- | :--- |
| **Rio Tinto / BHP / Vale Annual Reports (Iron Ore Segment)** | Basic: Supply & Demand | Annual Report | Data Analysis | Extract production volumes and "Market Outlook" sections. Ask: "According to Rio Tinto's 202X report, what was the primary driver for shipment guidance adjustments?" |
| **Australian Dept. of Industry: Resources and Energy Quarterly** | Basic: Supply & Demand | Gov Report | Trend / Chart | Use the "Iron Ore" chapter. Extract export forecasts and price outlooks. Ask: "Which country is projected to account for the largest share of export growth in 202X?" |
| **Fastmarkets MB Iron Ore Index Methodology** | Basic: Pricing & Spreads | Methodology | Logic | Compare with Platts. Ask about their specific data collection window (e.g., "What time window does Fastmarkets use for its daily index calculation?"). |
| **World Steel Association: Short Range Outlook** | Basic: Supply & Demand | Industry Report | Scenario | Use regional steel demand forecasts. Ask: "If steel demand in Emerging Economies is forecast to drop, how does this impact seaborne iron ore demand?" |
| **Baltic Exchange (BCI) Route Descriptions (C5/C3)** | Basic: Flow & Logistics | Route Guide | Matching | Use standard route definitions (e.g., C5 W.Australia-China). Ask: "Which Baltic route represents the Iron Ore trade from Tubarao to Qingdao?" |
| **SGX "Iron Ore - The Pulse of Asia" Insights** | Advanced: Market Logic | Research Article | Logic Reconstruction | Use SGX's own market commentary articles. Remove the "conclusion" about basis trends and ask the model to infer it from the provided supply/inventory context. |
| **RBA (Reserve Bank of Australia) Bulletin on Iron Ore** | Advanced: Macro/Political | Economic Paper | Event Impact | Use RBA's analysis of "Commodity Price Shocks". Ask model to simulate: "If Chinese stimulus slows down, how does RBA model the impact on Australia's terms of trade via iron ore?" |
| **News Archives: "Vale Dam Collapse" (Reuters/Bloomberg)** | Advanced: Shock Event | News Stream | Event Tree | Collect initial breaking news headlines from 2019. Ask: "Based on early reports of the Brumadinho dam collapse, which specific iron ore product premiums (e.g., pellet/high-grade) likely spiked first?" |
