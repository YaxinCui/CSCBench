# CSCBench: A Large-Scale Multidimensional Benchmark for Commodity Supply Chain Knowledge

## Abstract
Large Language Models (LLMs) have demonstrated remarkable capabilities in general domains, yet their proficiency in specialized industrial sectors—particularly the Commodity Supply Chain (CSC)—remains rigorously untested. The CSC sector is characterized by a unique "Physical-Financial Duality," where decision-making requires integrating logistical constraints, chemical properties, financial derivatives, and geopolitical dynamics. To bridge this gap, we introduce **CSCBench**, the first large-scale, bilingual (English/Chinese) benchmark dedicated to the commodity domain. CSCBench comprises over **15,000** problems derived from authoritative industry sources, structured along a novel **3D Framework**: **X-Categories** (spanning 20+ commodities with strategic anchors), **Y-Stages** (covering the full SCOR lifecycle), and **Z-Capabilities** (a 4-level cognitive hierarchy from retrieval to strategic gaming). We detail a semi-automated, human-in-the-loop pipeline for transforming unstructured industry intelligence into high-quality reasoning tasks. By establishing this rigorous testbed, we aim to accelerate the development of "Industrial AI Agents" capable of complex reasoning in the trillion-dollar commodity sector.

## 1. Introduction
The integration of Artificial Intelligence into industrial applications is shifting from simple automation to complex decision support. In the realm of commodities—energy, metals, and agriculture—agents must navigate a volatile environment where a single event (e.g., a drought in Brazil or a policy shift in China) can trigger chain reactions across global logistics, pricing, and derivatives markets. 

However, current evaluation benchmarks fall short in three key aspects:
1.  **Domain Mismatch**: General benchmarks (MMLU, C-Eval) lack specialized industrial knowledge. Financial benchmarks (FinEval) focus on corporate finance and accounting, ignoring the physical reality of commodities (e.g., blast furnace blending, crop seasonality).
2.  **Reasoning Shallowness**: Most benchmarks test static fact retrieval (L1). They rarely evaluate **multi-hop causal reasoning** (L3) or **strategic decision-making** under uncertainty (L4), which are critical for real-world traders and supply chain managers.
3.  **Lack of Structure**: Existing datasets are often unstructured collections of questions. They lack a diagnostic framework to pinpoint whether a model fails at "knowing the spec" (Knowledge) or "calculating the spread" (Reasoning).

To address these challenges, we propose **CSCBench**. Our contributions are:
*   **A 3D Diagnostic Framework**: Deconstructing domain competency into Categories (Breadth), Lifecycle Stages (Process), and Cognitive Capabilities (Depth).
*   **The "1+2" Representative Strategy**: A theoretically grounded selection of anchor commodities (Iron Ore, Soybeans, Dry Bulk) to maximize domain coverage efficiency.
*   **Advanced Reasoning Tasks**: Introducing novel task formats like *Event Impact Trees* and *Report Logic Reconstruction* to test deep industrial cognition.
*   **Scale and Quality**: A dataset of 15k+ questions constructed via a rigorous Human-in-the-loop pipeline from native industry sources.

## 2. Related Work
### 2.1 Benchmarks in Finance and Business
Recent works like FinEval, BizBench, and CFP-Exam have established standards for financial LLMs. These focus heavily on CPA/CFA exams, banking regulations, and corporate accounting. While valuable, they treat commodities as pure financial assets, overlooking the "physical constraints" (e.g., storage costs, shipping time, quality degradation) that are central to the supply chain.

### 2.2 AI in Supply Chain Management (SCM)
Research in AI for SCM has traditionally focused on Optimization (Operations Research) and Forecasting. Datasets here are often numerical tables for regression or MILP solvers. There is a lack of benchmarks that test the **semantic understanding** of supply chain dynamics—i.e., explaining *why* a disruption occurs and *how* to mitigate it strategically using natural language.

### 2.3 Reasoning Evaluation
Benchmarks like GSM8K focus on mathematical reasoning, while Big-Bench covers diverse logic tasks. CSCBench extends this by introducing **Domain-Specific Causal Reasoning**, where the "logic rules" are not common sense but derived from complex industrial mechanisms (e.g., arbitrage parity, chemical refining logic).

## 3. The 3D Evaluation Framework

### 3.1 X-Axis: Hierarchical Category Coverage
To cover the vast commodity universe efficiently, we employ a **"Core + Broad"** sampling strategy.
#### 3.1.1 The "1+2" Deep-Dive Anchors
*   **Iron Ore (The Macro Proxy)**: Chosen for its complexity in political economy and industrial chains. It tests sensitivity to policy (e.g., production cuts), macroeconomics (infrastructure cycles), and the "Steel-Iron-Coke" interdependency.
*   **Soybeans (The Closed Loop)**: Chosen to represent agriculture. It features a clear, recurring "Planting-Harvesting-Trading-Crushing" cycle, testing understanding of seasonality, weather impacts, and the crush spread (Bean-Meal-Oil).
*   **Dry Bulk Logistics (The Connector)**: Chosen as the infrastructure layer. It tests the understanding of derived demand (commodity flows -> freight demand) and spatial arbitrage (routes).

#### 3.1.2 Broad Coverage
We extend the benchmark to **20+** additional commodities (Crude Oil, Copper, Gold, Lithium, etc.) to test the model's ability to generalize core concepts (e.g., "Inventory" or "Basis") across different asset classes.

### 3.2 Y-Axis: SCOR-Aligned Lifecycle
We map evaluation tasks to the **SCOR (Supply Chain Operations Reference)** model standard:
*   **Plan**: Demand forecasting, supply network design.
*   **Source**: Procurement strategy, supplier selection, Incoterms negotiation.
*   **Make**: Production economics (e.g., refining margins), quality control, blending optimization.
*   **Deliver**: Logistics planning, inventory management, warehousing, freight derivatives.
*   **Return/Enable**: Reverse logistics, ESG compliance, risk management, trade finance.

### 3.3 Z-Axis: Cognitive Capability Pyramid
We propose a 4-level hierarchy to diagnose *depth* of intelligence.
*   **L1: Knowledge Retrieval (20%)**:
    *   *Task*: Fact-checking, Terminology Definition.
    *   *Example*: "What is the standard Fe content for the SGX Iron Ore contract?"
*   **L2: Computational Logic (30%)**:
    *   *Task*: Formula application, single-step deduction.
    *   *Example*: "Given the FOB price, freight, and exchange rate, calculate the Import Parity Price."
*   **L3: Complex Chain Reasoning (30%)**:
    *   *Task*: **Event Impact Trees**. Deducing multi-order effects.
    *   *Example*: "How does a dam collapse in Brazil eventually affect the high-low grade iron ore spread in China?" (Requires linking Supply Shock -> Grade Scarcity -> Mill Preference).
    *   *Task*: **Report Logic Reconstruction**. Reverse-engineering the causal graph from analyst reports.
*   **L4: Strategic Decision (20%)**:
    *   *Task*: **Gaming Scenarios**. Open-ended decision making under incomplete information.
    *   *Example*: "As a procurement director facing extreme volatility, design a hedging strategy that balances cost, risk, and liquidity."

## 4. Data Construction Pipeline

### 4.1 Source Aggregation
We prioritize **Native Industry Sources** over general web crawls to ensure authority.
*   **Regulatory**: Exchange Rulebooks (DCE, SGX, CME), ICC Rules.
*   **Market Intelligence**: Reports from UNCTAD, USDA, World Steel Association, and top-tier brokerages.
*   **Academic**: Courseware from MIT SCM, CFA Institute, and APICS.

### 4.2 Semi-Automated Construction
We use a **Human-in-the-loop** pipeline to scale up data generation while maintaining quality.
*   **Step 1: Chunking & Tagging**: Documents are segmented and tagged with (Commodity, Stage, Dimension).
*   **Step 2: Template-based Generation (L1/L2)**: We use rigorous templates (e.g., "Calculation Template", "Fact-Check Template") to generate QA pairs from structured data tables.
*   **Step 3: LLM-Augmented Extraction (L3/L4)**: GPT-4 is prompted with "Expert Personas" to extract causal chains and scenario narratives from unstructured reports.
*   **Step 4: Expert Verification**: A committee of 5 domain experts (Traders, Researchers) reviews sampled questions. We enforce a strict <2% error rate threshold.

### 4.3 Dataset Statistics
The final dataset consists of **15,200** questions.
*   **Language**: 50% Chinese, 50% English (Parallel contexts).
*   **Category Distribution**: 20% Iron Ore, 20% Soybean, 20% Dry Bulk, 40% Others.
*   **Capability Distribution**: Designed as L1:L2:L3:L4 = 2:3:3:2 to emphasize reasoning over rote memory.

## 5. Experimental Setup
We design the evaluation to benchmark representative LLMs (e.g., GPT-4, Claude 3, Llama 3, Qwen) and specialized financial models.
*   **Metrics**: 
    *   **Accuracy (Acc)** for L1/L2/L3 multiple-choice questions.
    *   **LLM-as-a-Judge** for L4 open-ended scenarios, scoring on *Logical Consistency*, *Risk Coverage*, and *Feasibility*.
*   **Baselines**: We compare zero-shot, few-shot (CoT), and RAG-augmented performance to analyze the impact of external knowledge.

## 6. Conclusion
CSCBench serves as a pioneering testbed for Industrial AI. By rigorously structuring domain knowledge and cognitive depth, it provides the community with a tool to measure and improve LLMs' ability to handle the complexities of the physical world's supply chain.

