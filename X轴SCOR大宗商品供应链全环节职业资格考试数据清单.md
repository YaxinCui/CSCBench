# X轴 SCOR 大宗商品供应链全环节职业资格考试数据清单 (v3.0)

本清单用于构建 **CSCBench** 数据集在 **X 轴 (Process / SCOR 模型)** 维度的评测数据。
本清单旨在指导 CSCBench 数据集在 X 轴（Process）维度的构建。所有选入的职业资格考试与认证体系均已映射至 SCOR (Supply Chain Operations Reference) 模型的标准环节：Plan (计划)、Source (采购)、Make (制造)、Deliver (交付)、Return (退货) 及 Enable (使能/风控/合规)
---

## SCOR 全流程 Top-5 代表考试（总计 5 个）
> 目标：**总共只保留 5 个代表性考试**，在不牺牲覆盖面的前提下，覆盖 SCOR 全流程（Plan/Source/Make/Deliver/Return，以及横切的 Enable/合规/风控）。同时满足：**至少 2 个中文**、**至少 2 个英文**。

| 代表考试（Top-5） | 语言 | 覆盖的 SCOR 环节 | 选择理由（面向题库构建） |
|---|---|---|---|
| ASCM **CSCP** | 英语 | Plan / Source / Deliver / Enable | 端到端规划与协同的“情景决策题”密集，适合 L3/L4 的计划与策略推理。 |
| ASCM **CPIM** | 英语 | Plan / Make / Enable | 生产计划/库存/MRP 等“计算与逻辑链”题型高度结构化，最能代表 Make 的过程推理。 |
| **CSDG** | 英语 | Return / Enable | 大宗“退货”更常体现为违约/索赔/履约担保与争议处置；保函条款推理贴合风险闭环。 |
| **SCMP** | 中文 | Plan / Source / Make / Deliver / Return / Enable | 中文语境下端到端供应链能力的系统化题源，可对照国际认证（CSCP/CPIM）。 |
| **CCBA 关务水平测试** | 中文 | Deliver / Enable | 通关/归类/税则合规是跨境交付关键瓶颈；HS Code 归类题适合规则推理与信息抽取。 |

> 备注：其余考试仍保留在下方作为“备选库”，用于更细粒度的子场景切片（如港澳台/新加坡准入、海运租船、制裁合规、ESG 等）。

### 1
*   **序号、名称与缩写**: **ASCM CSCP** (Certified Supply Chain Professional)
*   **发布单位**: ASCM (美国供应链管理协会)
*   **官网**: [https://www.ascm.org/cscp](https://www.ascm.org/cscp)
*   **在 SCOR 环节位置**: **Plan (核心)** / Source / Deliver / Enable
*   **考试支持的语言**: **英语**
*   **考试题型类型与题目说明**:
    *   **题量/时长**: 150 题 / 3.5 小时。
    *   **题型**: **情景判断单选**。
    *   **主题**: 题目常设定复杂的跨国供需失衡场景，考察端到端战略协同能力。
*   **其他说明**: 全球供应链战略规划的最佳基准。

### 2
*   **序号、名称与缩写**: **SCMP** (供应链管理专家)
*   **发布单位**: CFLP (中国物流与采购联合会)
*   **官网**: [https://zzscmp.com/](https://zzscmp.com/)
*   **在 SCOR 环节位置**: **Plan / Source / Make / Deliver / Return / Enable** (全环节)
*   **考试支持的语言**: **中文**
*   **考试题型类型与题目说明**:
    *   **题型**: 客观题为主（机考为主）。
    *   **模块/主题**: 运作、规划、环境、战略与领导力（以官方当期大纲为准）。
*   **其他说明**: 中国本土权威认证，补充了中国法律法规与产业实践视角的管理数据。

### 3
*   **序号、名称与缩写**: **ISM CPSM** (Certified Professional in Supply Management)
*   **发布单位**: ISM (美国供应管理协会)
*   **官网**: [https://www.ismworld.org](https://www.ismworld.org)
*   **在 SCOR 环节位置**: **Source (核心)** / Plan
*   **考试支持的语言**: **英语** / 中文 (国内有引进)
*   **考试题型类型与题目说明**:
    *   **题量**: 3 个考试模块，每科约 165-180 题。
    *   **主题**: 供应管理核心、整合供应管理、领导力与转型。
*   **其他说明**: **美系采购标准**。与英系 CIPS 形成对照，补充“成本导向 vs 关系导向”的采购思维差异数据。

### 4
*   **序号、名称与缩写**: **CIPS Qualifications** (Level 4/5/6)
*   **发布单位**: CIPS (英国皇家采购与供应学会)
*   **官网**: [https://www.cips.org](https://www.cips.org)
*   **在 SCOR 环节位置**: **Source (核心)** / Enable
*   **考试支持的语言**: **英语**
*   **考试题型类型与题目说明**:
    *   **题型**: **主观论述题 (Essay)**。
    *   **主题**: 商业需求、合同法、谈判策略。
*   **其他说明**: **英系/全球采购标准**。其论述题适合构建高阶决策 (L4) 数据。

### 5
*   **序号、名称与缩写**: **GAFTA Gdlp** (GAFTA Distance Learning Programme)
*   **发布单位**: GAFTA (全球谷物和饲料贸易协会)
*   **官网**: [https://www.gafta.com/education](https://www.gafta.com/education)
*   **在 SCOR 环节位置**: **Deliver / Source / Return** (农产品贸易规则)
*   **考试支持的语言**: **英语**
*   **考试题型类型与题目说明**:
    *   **题型**: 模块化考试 (知识问答 + 案例)。
    *   **主题**: **GAFTA 合同条款 (Contract No.48/49等)**、滞期费计算、仲裁规则。
*   **其他说明**: **新增**。全球 80% 的谷物贸易使用 GAFTA 规则。这是构建**农产品 (Soybean, Corn)** 贸易逻辑必不可少的数据源。

### 6
*   **序号、名称与缩写**: **ACAMS CGSS** (Certified Global Sanctions Specialist)
*   **发布单位**: ACAMS (公认反洗钱师协会)
*   **官网**: [https://www.acams.org](https://www.acams.org)
*   **在 SCOR 环节位置**: **Enable (制裁合规)**
*   **考试支持的语言**: **英语** / 中文
*   **考试题型类型与题目说明**:
    *   **题量**: 100 题 / 3.5 小时。
    *   **主题**: 联合国/美国/欧盟制裁机制、筛查黑名单、规避制裁识别。
*   **其他说明**: **新增**。针对大宗商品（能源、金属）极易触犯的长臂管辖风险，构建“地缘政治合规”评测数据。

### 7
*   **序号、名称与缩写**: **ASCM CPIM** (Certified in Planning and Inventory Management)
*   **发布单位**: ASCM
*   **官网**: [https://www.ascm.org/cpim](https://www.ascm.org/cpim)
*   **在 SCOR 环节位置**: **Make (核心)** / Plan
*   **考试支持的语言**: **英语**
*   **考试题型类型与题目说明**:
    *   **题型**: **计算推理**。
    *   **主题**: MPS/MRP 运算逻辑、库存控制。
*   **其他说明**: 工厂侧计划与控制的权威，适合 CoT 数据构建。

### 8
*   **序号、名称与缩写**: **ASCM CLTD** (Certified in Logistics, Transportation and Distribution)
*   **发布单位**: ASCM
*   **官网**: [https://www.ascm.org/cltd](https://www.ascm.org/cltd)
*   **在 SCOR 环节位置**: **Deliver (核心)**
*   **考试支持的语言**: **英语**
*   **考试题型类型与题目说明**:
    *   **主题**: 仓储、运输、物流网络设计。
*   **其他说明**: 通用物流能力标准。

### 9
*   **序号、名称与缩写**: **ICS Professional Qualifications** (特许船舶经纪人)
*   **发布单位**: ICS (Institute of Chartered Shipbrokers)
*   **官网**: [https://www.ics.org.uk](https://www.ics.org.uk)
*   **在 SCOR 环节位置**: **Deliver** (海运)
*   **考试支持的语言**: **英语**
*   **考试题型类型与题目说明**:
    *   **题型**: **纯论述题**。
    *   **主题**: 租船实务、航运法律。
*   **其他说明**: 海运散货/油轮的垂直领域权威。

### 10
*   **序号、名称与缩写**: **中国报关协会“关务水平测试”** (CCBA)
*   **发布单位**: 中国报关协会
*   **官网**: [http://www.china-cba.net](http://www.china-cba.net)
*   **在 SCOR 环节位置**: **Deliver** (通关)
*   **考试支持的语言**: **中文**
*   **考试题型类型与题目说明**:
    *   **核心主题**: **商品归类 (HS Code)**。
*   **其他说明**: 中国通关技能事实标准。

### 11
*   **序号、名称与缩写**: **GARP SCR** (Sustainability and Climate Risk)
*   **发布单位**: GARP
*   **官网**: [https://www.garp.org/scr](https://www.garp.org/scr)
*   **在 SCOR 环节位置**: **Source** / Enable (ESG)
*   **考试支持的语言**: **英语**
*   **主题**: 气候风险、绿色供应链。补齐 ESG 维度。

### 12
*   **序号、名称与缩写**: **CSDG** (Certificate for Specialists in Demand Guarantees)
*   **发布单位**: LIBF / ICC
*   **官网**: [https://www.libf.ac.uk/csdg](https://www.libf.ac.uk/csdg)
*   **在 SCOR 环节位置**: **Return** / Enable
*   **考试支持的语言**: **英语**
*   **主题**: 履约保函、违约赔偿。

### 13
*   **序号、名称与缩写**: **CDCS** (Certified Documentary Credit Specialist)
*   **发布单位**: LIBF / ICC
*   **官网**: [https://www.libf.ac.uk](https://www.libf.ac.uk)
*   **在 SCOR 环节位置**: **Enable** / Deliver
*   **考试支持的语言**: **英语**
*   **核心题型**: **单据找茬**。极高价值的信息抽取与规则推理数据。

### 14
*   **序号、名称与缩写**: **GARP FRM** (Financial Risk Manager)
*   **发布单位**: GARP
*   **官网**: [https://www.garp.org/frm](https://www.garp.org/frm)
*   **在 SCOR 环节位置**: **Enable (风控)**
*   **考试支持的语言**: **英语**
*   **主题**: 市场/信用风险模型。适合数值推理。

### 15
*   **序号、名称与缩写**: **U.S. Licensed Customs Broker Exam (CBLE)**
*   **发布单位**: U.S. CBP
*   **官网**: [https://www.cbp.gov](https://www.cbp.gov)
*   **在 SCOR 环节位置**: **Enable (合规)**
*   **考试支持的语言**: **英语**
*   **题型**: **开卷查询**。适合 RAG 评测。

### 16
*   **序号、名称与缩写**: **中国期货从业人员资格考试**
*   **发布单位**: 中国期货业协会
*   **官网**: [http://www.cfachina.org](http://www.cfachina.org)
*   **在 SCOR 环节位置**: **Enable (合规)**
*   **考试支持的语言**: **中文**
*   **其他说明**: 建议包含“期货投资分析”科目。

### 17
*   **序号、名称与缩写**: **NISM-Series-XVI**
*   **发布单位**: NISM (印度)
*   **官网**: [https://www.nism.ac.in](https://www.nism.ac.in)
*   **在 SCOR 环节位置**: **Enable (合规)**
*   **考试支持的语言**: **英语**
*   **其他说明**: 印度商品衍生品规则。

### 18
*   **序号、名称与缩写**: **JSE Registered Persons Examinations**
*   **发布单位**: SAIFM (南非)
*   **官网**: [https://saifm.co.za](https://saifm.co.za)
*   **在 SCOR 环节位置**: **Enable (准入)**
*   **考试支持的语言**: **英语**
*   **其他说明**: 覆盖农产品/矿产衍生品规则。

### 19
*   **序号、名称与缩写**: **EACFFPC**
*   **发布单位**: KESRA (东非)
*   **官网**: [https://www.kesra.ac.ke](https://www.kesra.ac.ke)
*   **在 SCOR 环节位置**: **Deliver**
*   **考试支持的语言**: **英语**
*   **其他说明**: 东非通关与货代合规。

### 20
*   **序号、名称与缩写**: **HKSI Licensing Examination (LE)**（证券及期货从业员资格考试）
*   **发布单位**: 香港证券及投资学会（HKSI）/ 香港证券及期货事务监察委员会（SFC，持牌监管框架）
*   **官网**: [https://www.hksi.org/qualification/examinations/licensing-examination-for-securities-and-futures-intermediaries/overview/](https://www.hksi.org/qualification/examinations/licensing-examination-for-securities-and-futures-intermediaries/overview/)
*   **在 SCOR 环节位置**: **Enable (合规/准入)**（期货合约交易等受规管活动）/ Plan（对冲与衍生品基础认知）
*   **考试支持的语言**: **中文 / 英语**（以HKSI当期考试安排为准）
*   **考试题型类型与题目说明**:
    *   **题型**: 客观题为主（法规、市场结构、衍生品知识、操守与合规要求）。
    *   **主题**: 牌照法规基础、衍生品与期货市场运作、职业操守、合规红线（用于构造“跨市场合规差异”题）。
*   **其他说明**: 对“离岸/转口/香港市场准入”场景很关键，适合作为中文与英文双语合规题源。

### 21
*   **序号、名称与缩写**: 台湾证券/期货从业资格测验（证基会测验体系）
*   **发布单位**: 证券暨期货市场发展基金会（SFI）
*   **官网**: [https://www.sfi.org.tw/](https://www.sfi.org.tw/)
*   **在 SCOR 环节位置**: **Enable (合规/准入)** / Plan（衍生品与风险管理基础认知）
*   **考试支持的语言**: **中文**（通常为繁体中文；以官方公告为准）
*   **考试题型类型与题目说明**:
    *   **题型**: 客观题为主（法规+业务规则+产品知识）。
    *   **主题**: 证券/期货相关法规、交易与结算制度、职业道德与合规边界（适合构造“台湾市场规则/术语差异”题）。
*   **其他说明**: 用于补齐“港澳台”中文语境下的衍生品准入与合规能力评测。

### 22
*   **序号、名称与缩写**: **SIPMM**（Singapore Institute of Purchasing and Materials Management 采购与供应管理认证/文凭）
*   **发布单位**: SIPMM（新加坡采购与物料管理机构）
*   **官网**: [https://sipmm.edu.sg/](https://sipmm.edu.sg/)
*   **在 SCOR 环节位置**: **Source (采购/寻源)** / Enable（合同与治理）
*   **考试支持的语言**: **英语为主**（部分项目/授课可能对华语人群提供中文支持；以课程/考试安排为准）
*   **考试题型类型与题目说明**:
    *   **题型**: 课程评估/考试（常见为客观题+案例/作业，视项目而定）。
    *   **主题**: 采购流程、供应商管理、合同与谈判、采购治理（可用于构造“新加坡实践导向采购题”）。
*   **其他说明**: 新加坡是大宗贸易枢纽，此类认证能补齐“东南亚采购实践”视角。

### 23
*   **序号、名称与缩写**: **Singapore Logistics Association (SLA)**（物流/供应链培训与行业认证项目）
*   **发布单位**: Singapore Logistics Association（新加坡物流协会）
*   **官网**: [https://www.sla.org.sg/](https://www.sla.org.sg/)
*   **在 SCOR 环节位置**: **Deliver (物流/仓储/运输)** / Enable（安全与运营规范）
*   **考试支持的语言**: **英语为主**（如有中文授课/资料通常由培训项目提供；以当期课程说明为准）
*   **考试题型类型与题目说明**:
    *   **题型**: 课程评估/考试（可能包含客观题、案例、作业/项目，视项目而定）。
    *   **主题**: 仓储运营、运输与配送、港口/枢纽协同、运营KPI与合规（适合构造“枢纽型物流执行”题）。
*   **其他说明**: 对“新加坡转运/港航枢纽”场景的数据构建价值高，建议作为 Deliver 侧的区域对照来源。
