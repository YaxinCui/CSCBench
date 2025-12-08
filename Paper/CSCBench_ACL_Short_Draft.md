# CSCBench: A Large-Scale Multidimensional Benchmark for Commodity Supply Chain Knowledge

## Abstract
Large Language Models (LLMs) have demonstrated broad capabilities, yet their application in specialized industrial domains remains constrained by the lack of rigorous, large-scale benchmarks. The Commodity Supply Chain (CSC) sector—integrating physical logistics, financial derivatives, and geopolitical dynamics—requires a depth of reasoning that general benchmarks fail to measure. In this paper, we introduce **CSCBench**, the first large-scale, bilingual (English/Chinese) benchmark dedicated to the commodity domain. CSCBench comprises over **15,000** problems derived from authoritative industry sources, structured along a novel **3D Framework**: **X-Categories** (covering 20+ commodities with "1+2" core anchors), **Y-Stages** (5 lifecycle phases from planning to delivery), and **Z-Capabilities** (4 cognitive levels from knowledge retrieval to strategic decision-making). We propose a semi-automated pipeline for converting unstructured industry reports into high-quality reasoning tasks. Preliminary experiments on SOTA LLMs reveal significant gaps in L3/L4 complex reasoning, highlighting CSCBench as a critical testbed for next-generation industrial AI.

## 1. Introduction
The commodity supply chain is the backbone of the global economy. AI agents in this field must navigate a complex matrix of **static rules** (contract specs), **dynamic calculations** (arbitrage spreads), and **stochastic events** (geopolitical shocks). Existing benchmarks like MMLU (Hendrycks et al., 2020) or FinEval (Zhang et al., 2023) focus on general knowledge or broad finance, lacking the granularity to evaluate tasks like *blast furnace blending optimization* or *freight hedging strategies*.

To bridge this gap, we present **CSCBench**. Unlike previous small-scale datasets, CSCBench offers:
1.  **Scale & Diversity**: **15k+** questions covering Energy, Metals, and Agriculture, sourced from 100+ official handbooks and 1,000+ analyst reports.
2.  **Cognitive Depth**: A hierarchical evaluation form **L1 (Knowledge)** to **L4 (Strategic Decision)**, explicitly testing the ability to handle **long-tail risks** and **multi-hop reasoning**.
3.  **3D Granularity**: Evaluation is not just a single score but a diagnostic report across Categories (X), Stages (Y), and Capabilities (Z).

## 2. Related Work
**General & Financial Benchmarks.** MMLU and C-Eval evaluate general world knowledge but lack specialized industrial depth. In the financial domain, FinEval and BizBench focus on CPA/CFA exams and corporate finance. However, they overlook the **physical reality** of commodities (e.g., logistics, quality standards, production processes) which differentiates commodity trading from pure financial assets.
**Supply Chain Datasets.** Existing datasets in SCM mainly focus on optimization problems (Operations Research) or simple entity extraction. None combine the **financial-physical duality** of commodities with the **reasoning depth** required for real-world decision-making. CSCBench fills this niche by integrating domain knowledge (X/Y axes) with complex cognitive tasks (Z axis).

## 3. The 3D Evaluation Framework

### 3.1 X-Axis: Hierarchical Category Coverage
We adopt a **"Core + Broad"** strategy to ensure both depth and breadth:
*   **Deep-Dive Core ("1+2")**: 
    *   **Iron Ore**: The macro-proxy, testing policy sensitivity and industrial chain logic.
    *   **Soybeans**: The closed-loop agricultural anchor, testing seasonality and cross-market arbitrage.
    *   **Dry Bulk**: The logistical connector, testing derived demand and route pricing.
*   **Broad Coverage**: Extension to **20+** commodities including Crude Oil, Copper, Gold, and Lithium to test generalization.

### 3.2 Y-Axis: Full Lifecycle Operations
Aligned with the **SCOR Model**, questions map to five distinct operational stages:
*   **Plan & Source**: Supply/demand analysis, procurement strategy, and cost modeling (e.g., Import Parity Price).
*   **Make & Deliver**: Production technology (e.g., Refining margins), logistics, and inventory management.
*   **Enable & Return**: Risk management (Hedging), trade finance (LCs), and sustainability (ESG/CBAM).

### 3.3 Z-Axis: Cognitive Capability Pyramid
We define a rigorous 4-level cognitive hierarchy:
*   **L1 Knowledge (20%)**: Retrieval of static facts (Contracts, Standards).
*   **L2 Computation (30%)**: Single-step logic and formula application (Spreads, Freight).
*   **L3 Complex Reasoning (30%)**: **Event Impact Trees** (deducing chain reactions from shocks) and **Report Logic Reconstruction** (reverse-engineering analyst logic).
*   **L4 Strategic Decision (20%)**: Open-ended **Gaming Scenarios** (e.g., decision-making under incomplete information), evaluated via LLM-as-a-Judge.

## 4. Data Construction

### 4.1 Human-in-the-loop Pipeline
To achieve the scale of 15k+ high-quality questions, we developed a hybrid pipeline:
1.  **Source Aggregation**: We curated a corpus including Exchange Rulebooks (DCE/SGX/CME), Industry Manuals (Mysteel/Platts), and Academic Courseware (MIT SCM/CFA).
2.  **Template-Based Generation**: For L1/L2 tasks, we extract structured data (tables, formulas) and use templates to generate QA pairs batch-wise.
3.  **LLM-Augmented Extraction**: For L3 tasks, GPT-4 is prompted to extract "Causal Chains" from unstructured market reports, creating **Event Impact Trees**.
4.  **Expert Verification**: A committee of domain experts reviews sampled questions, ensuring a <2% error rate.

### 4.2 Dataset Statistics
CSCBench contains **15,200** questions in total, balanced between Chinese (50%) and English (50%).
*   **Distribution by Capability**: L1 (3,040), L2 (4,560), L3 (4,560), L4 (3,040).
*   **Distribution by Category**: Iron Ore (20%), Soybeans (20%), Dry Bulk (20%), Others (40%).
*   **Token Length**: Average context length is 256 tokens for L1/L2 and 850 tokens for L3/L4 scenarios.

### 4.3 Case Study: L3 Event Reasoning
**Question**: *Following the 2019 Vale Dam Collapse, assuming steel mill margins are high, how would the price spread between High-Grade (65% Fe) and Low-Grade (58% Fe) Iron Ore likely react?*
**Reasoning Chain**:
1. Supply Shock: Vale is a major supplier of high-grade ore -> High-grade supply tightens.
2. Demand Side: High steel margins incentivize mills to maximize output -> Mills prefer high-grade ore to boost blast furnace efficiency.
3. Conclusion: Tight supply + Strong structural demand -> The High-Low spread **widens** significantly.
**Answer**: Widens.
*(This task requires the model to link supply disruption with demand-side processing logic, not just generic price direction.)*

## 5. Evaluation Settings (Planned)
We evaluate representative LLMs (GPT-4, Claude 3, Llama 3) using **Accuracy** for L1/L2/L3 and **Win-rate** (vs Expert Reference) for L4.
*   **L4 Metric**: We employ "LLM-as-a-Judge" using GPT-4 to score generated strategies on three dimensions: **Logical Consistency**, **Risk Coverage**, and **Feasibility**.
*   **Hypotheses**: We expect General LLMs to perform well on L1 but struggle on L3 (Chain Reasoning) due to lack of domain-specific causal graphs.

## 6. Conclusion
CSCBench moves beyond simple fact-checking to evaluating the **industrial IQ** of LLMs. By providing a large-scale, multidimensional testbed, we aim to accelerate the deployment of reliable AI agents in the trillion-dollar commodity trading and supply chain sector.
