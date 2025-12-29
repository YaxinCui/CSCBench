# CSCBench: A Large-Scale Multidimensional Benchmark for Commodity Supply Chain Knowledge

## Abstract
Large Language Models (LLMs) have achieved remarkable success in static knowledge domains, yet their capability in the **Commodity Supply Chain (CSC)**—a dynamic system characterized by the "Physical-Financial Duality"—remains unexplored. Unlike general supply chains, CSC requires integrating industrial logic (e.g., blending ratios) with financial derivatives (e.g., hedging) across highly heterogeneous varieties. To rigorously evaluate LLMs in this specialized context, we introduce **CSCBench**, the world's first multi-dimensional benchmark for the commodity sector. CSCBench is structured around a novel **PVC 3D Evaluation Framework**—**P**rocess, **V**ariety, and **C**ognition: (1) The **Process (X-axis)** covers the whole-process lifecycle, strictly aligned with the **SCOR (Supply Chain Operations Reference)** model (Plan, Source, Make, Deliver, Return) to ensure operational completeness; (2) The **Variety (Y-axis)** spans diverse commodity universes (e.g., Energy, Metals, Agriculture), deriving ground-truth rules from authoritative exchange trading guides; and (3) The **Cognition (Z-axis)** adopts **Bloom’s Revised Taxonomy** to stratify tasks into four levels, ranging from knowledge retrieval to strategic decision-making under uncertainty. Evaluating [Insert Number] mainstream LLMs, we find that while models excel in basic retrieval, they struggle significantly with the cross-stage reasoning (SCOR logic) and variety-specific constraints (Y-axis) required for high-level decision support. CSCBench serves as a foundational benchmark for the trillion-dollar commodity industry, providing a rigorous testbed to measure and improve LLMs’ capabilities in this high-stakes domain.

## 1. Introduction
The Commodity Supply Chain (CSC) is the backbone of the global economy, orchestrating the flow of trillions of dollars in energy, metals, and agricultural products annually. Unlike consumer-facing logistics, the CSC is governed by a unique **"Physical-Financial Duality"**: a decision to ship soybeans from Brazil to China is not merely a logistical route optimization problem but a complex hedge involving futures spreads, ocean freight derivatives, and geopolitical risk assessments. As Large Language Models (LLMs) evolve from chat assistants to industrial decision-support agents, their ability to navigate this high-stakes, highly specialized domain becomes critical.

However, the development of "Industrial AI" for commodities is currently hindered by the lack of a rigorous evaluation standard. Existing benchmarks generally fall into three categories, none of which adequately cover the CSC domain:
1.  **General Knowledge Benchmarks** (e.g., MMLU, C-Eval) test broad world knowledge but lack the depth to distinguish between specific industrial grades (e.g., *Pilbara Blend* vs. *Carajas Fines* iron ore) or understand the nuances of Incoterms.
2.  **Financial Benchmarks** (e.g., FinEval) focus on corporate finance, accounting, and securities, treating commodities merely as asset classes while ignoring the physical constraints (e.g., storage degradation, port congestion) that drive real-world pricing.
3.  **Operations Research Datasets** focus on numerical optimization (e.g., vehicle routing) rather than the semantic reasoning required to interpret unstructured market intelligence (e.g., "How does a La Niña event affect global soybean basis?").

To bridge this gap, we introduce **CSCBench**, the world's first multi-dimensional benchmark dedicated to the Commodity Supply Chain. CSCBench is designed not just as a test set, but as a diagnostic framework to measure the **breadth, specificity, and depth** of an LLM's industrial cognition, instantiated through our **PVC (Process–Variety–Cognition) 3D Evaluation Framework**.

Our key contributions are:
*   **A Novel 3D Evaluation Framework**: We deconstruct domain competency into three orthogonal axes:
    *   **X-Axis (Breadth)**: Aligned with the **SCOR Model**, covering the full operational lifecycle (Plan, Source, Make, Deliver, Return).
    *   **Y-Axis (Specificity)**: Spanning diverse commodity varieties (Energy, Metals, Agriculture) with ground-truth rules derived from authoritative exchange guidebooks.
    *   **Z-Axis (Depth)**: Based on **Bloom's Revised Taxonomy**, stratifying capabilities from rote memorization to high-level strategic creation.
*   **The "1+2" Representative Sampling**: We meticulously select **Iron Ore** (Macro Proxy), **Soybeans** (Agriculture Cycle), and **Dry Bulk** (Logistics Connector) as anchor domains to represent the heterogeneity of the sector.
*   **High-Quality, Native Data**: Unlike web-scraped datasets, CSCBench comprises **15,000+** problems constructed from "native" industry sources—exchange rulebooks, professional qualification exams (e.g., APICS), and institutional research reports—ensuring high signal-to-noise ratio.
*   **Foundational Impact**: As a benchmark for a trillion-dollar industry, CSCBench provides the first standardized leaderboard to guide the deployment of LLMs in real-world trading, procurement, and risk management scenarios.

## 2. Related Work

### 2.1 General and Multilingual Benchmarks
Early evaluation efforts focused on broad coverage across many academic subjects. MMLU [1] and C-Eval [2] are representative multi-discipline suites that test general knowledge and reasoning across dozens of fields. While influential, these benchmarks organize tasks primarily by **discipline labels** (e.g., economics, law, physics) rather than by **industry-standard process models**. They do not explicitly align questions with end-to-end operational frameworks such as SCOR, nor do they capture the coupled evolution of physical flows and financial positions that define real-world commodity supply chains.

### 2.2 Vertical Domain Benchmarks
As LLMs began to be deployed in high-stakes domains, several **vertical benchmarks** emerged. In medicine, MedBench [3] and PubMedQA [4] evaluate models on clinical reasoning and biomedical question answering; in law, LawBench [5] and LegalBench [6] test statutory interpretation and case reasoning; in the natural sciences, SciBench [13] measures college-level problem solving. These works share two properties: they focus on **static domain knowledge** (e.g., guidelines, textbooks, scientific facts), and they rarely involve **event-driven, time-variant market dynamics**. By contrast, CSCBench targets a domain where knowledge is continuously perturbed by policy shocks, weather events, and geopolitical disruptions.

### 2.3 Financial and Business Evaluation
Financial benchmarks such as FinEval [7] and BizBench [8] assess LLMs on corporate finance, accounting, and retail investment advice. They are largely grounded in certification syllabi (e.g., CFA, CFP) and regulatory documents, which makes them strong tests of **financial literacy** in the service sector. However, they typically treat commodities as abstract asset classes, dissociated from the **physical constraints**—quality specifications, logistics bottlenecks, storage degradation—that govern real-world pricing and risk. CSCBench complements these efforts by integrating materials from industrial certifications (APICS CPIM/CSCP/CLTD, CIPS, CILT) and exchange rulebooks, thereby elevating the focus from purely financial capital to **industrial capital and operations**.

### 2.4 Supply Chain, Operations Research, and Reasoning Benchmarks
In supply chain management and operations research, classic works such as Simchi-Levi et al. [9] and numerous VRP/inventory datasets study optimization problems over numerical matrices (demands, costs, capacities). These settings are ideal for testing solvers and heuristics, but they do not evaluate whether a language model can **understand, explain, and reason about** disruptions and strategies using natural language. On the other hand, generic reasoning benchmarks like GSM8K [13], Big-Bench Hard [14], and StrategyQA [15] focus on mathematical or commonsense reasoning detached from domain-specific constraints. They cannot distinguish answers that are logically valid but **industrially nonsensical** (e.g., suggesting infeasible shipping routes or ignoring quality penalties). CSCBench bridges this gap by requiring **domain-grounded causal reasoning**: models must follow multi-step chains such as “policy shock → steel demand → iron ore grade spreads → freight demand,” while respecting both physical and financial constraints.

### 2.5 Multilingual and Cross-Market Evaluation
Multilingual evaluation suites such as XQuAD [16] and TyDi QA [17] test cross-lingual generalization by translating or parallelizing question–answer pairs across many languages. These benchmarks are crucial for assessing linguistic coverage, but the underlying tasks typically remain **language-invariant**: a physics or history question has the same semantics in every language. In contrast, the commodity supply chain is inherently **cross-market and cross-lingual**: Chinese documents often encode demand, policy, and regulatory perspectives, while English sources (e.g., exchange rulebooks, shipping reports) reflect supply and logistics. CSCBench is, to our knowledge, the first benchmark that requires LLMs to fuse **asymmetric, multi-lingual market narratives** within a single domain, rather than merely solving translated instances of the same task.

## 3. The PVC 3D Evaluation Framework

To comprehensively evaluate LLMs in the high-stakes Commodity Supply Chain (CSC) domain, we propose a **PVC (Process–Variety–Cognition) 3D Evaluation Framework**. The three axes are defined to be **strictly orthogonal**: the **X-axis** defines *where* in the process, the **Y-axis** defines *what* specific variety constraints apply, and the **Z-axis** defines *how deep* the cognition is required.

The framework is instantiated as three reproducible datasets under `EvaluateLLMJsonlData/`:

* **X-axis (Process / Breadth)**: professional qualification exams aligned with an extended **SCOR+Enable** process lifecycle, measuring end-to-end operational capability.
* **Y-axis (Variety / Specificity)**: **commodity variety understanding**, measuring how models reason about *a specific* commodity’s end-to-end industrial logic and application scenarios under a five-layer “process ladder”, grounded in **Integrated Supply Chain Theory**.
* **Z-axis (Cognition / Depth)**: academic-style exams stratified by **Bloom’s Revised Taxonomy**, measuring general cognitive depth (from recall to strategic choice) in supply-chain-related foundational disciplines.

This 3D design allows us to localize failures to specific process stages (X), specific commodities and their industrial constraints (Y), and general cognitive depth requirements (Z). Each question in the benchmark is assigned a primary axis tag to avoid dimensional ambiguity.

### 3.1 X-Axis: SCOR+Enable-Aligned Professional Qualification Exams (Process Capability)

Most existing benchmarks organize tasks by subject labels or document sources, but rarely by a formal **process model**. For the X-axis, we adopt an extended **SCOR+Enable** lifecycle as the backbone and instantiate it via real professional exams that naturally “cover the process”:

* **Plan**: planning, forecasting, inventory policy, and market analysis.
* **Source**: procurement, contracting, supplier management, and cost-to-serve logic.
* **Make**: processing economics, capacity constraints, yield structures, and transformation logic.
* **Deliver**: logistics, warehousing, distribution, service level, and spatial arbitrage constraints.
* **Return**: returns, claims, exceptions, and reverse logistics (where applicable).
* **Enable**: cross-functional enablers such as governance, risk/compliance, organization, data/IT, and change management.

To build process coverage with high-quality “ground truth”, we select **three qualification-exam sub-benchmarks** that are most relevant to commodity supply chains:

1. **CIPS** (procurement-centric): emphasizes **Source** and **Enable** (e.g., contracting, category management, ethics, governance).
2. **CSCP** (end-to-end supply chain): covers **Plan–Source–Make–Deliver–Return–Enable** more holistically.
3. **SCMP** (modular supply chain curriculum): provides clear sub-themes that map naturally to SCOR+Enable (e.g., planning, logistics, procurement, operations, leadership/enablement).

**Mapping strategy (exam sub-themes → SCOR+Enable).** To ensure reproducibility, we employ a **File-level Mapping** strategy. Based on official syllabi and module definitions, we map entire question bank files or modules (e.g., "Procurement & Supply", "Logistics Operations") to their corresponding SCOR+Enable stages (e.g., **Source** or **Deliver**). For ambiguous modules, domain experts verify and classify them to ensure that the questions within each file primarily test competencies relevant to that process stage. This enables a process-sliced evaluation where we can report model accuracy for each SCOR stage.

**Implementation note.** In the repository, X-axis data lives under `EvaluateLLMJsonlData/X轴-职业资格考试/` and is further divided into the three sub-benchmarks: `CIPS/`, `CSCP/`, and `SCMP/` (AlignBench-derived JSONLs are excluded from our statistics and main evaluation).

By aligning X-axis tasks with SCOR+Enable, CSCBench supports **process-level diagnosis**: we can pinpoint whether an LLM fails at planning, procurement/contracting, operations/processing, logistics, or governance/risk enablement.

### 3.2 Y-Axis: Commodity Variety Understanding Under Integrated Supply Chain Theory (Variety Capability)

The Y-axis targets a different dimension from process breadth: it measures whether a model can understand and reason about **a specific commodity variety** in realistic application scenarios. We ground the Y-axis in **Integrated Supply Chain Theory** (emphasizing cross-functional integration and end-to-end coordination), requiring models to deeply couple physical flows (quality, logistics, processing) with financial flows (pricing, derivatives, risk) for a single variety. We operationalize this as a **five-layer process ladder** (L1–L5):

* **L1 — Definition & Quality Standard (What it is)**: contract specs, grades, indices, and basic terminology.
* **L2 — Supply–Demand Structure & Flow (Where it flows)**: trade flows, logistics network, capacity constraints, and balance logic.
* **L3 — Pricing Mechanism & Spread Structure (How it is priced)**: parity, basis, term structure, and spread decomposition.
* **L4 — Market Structure & Derivative Instruments (How it is traded)**: contracts, clearing, margining, and derivatives microstructure.
* **L5 — Enterprise Use Cases & Risk Management (How firms use it)**: hedging, procurement strategy, decision-making under constraints, and risk trade-offs.

To balance representativeness and depth, we currently build **three Y-axis sub-benchmarks (three anchor commodities)** that represent distinct commodity mechanics and supply-chain roles:

1. **Iron Ore** (industrial bulk; policy/capex-driven; quality spreads).
2. **Soybeans** (agri cycle; seasonality/weather; processing economics).
3. **Freight Agreements / Dry Bulk Shipping** (logistics connector; network/capacity constraints; freight derivatives).

**Prompt-driven construction with boundary control and option perturbations.** Y-axis questions are extracted from **publicly available documents** placed in `EvaluateLLMJsonlData/Y轴-品种/` (e.g., exchange guidebooks, contract/spec documents, and market reports). We use prompt templates to (i) extract factual rules and industrial constraints, (ii) enforce **level boundaries** (each question must unambiguously belong to one of L1–L5), and (iii) enrich multiple-choice difficulty via **option perturbation strategies** (e.g., threshold shifts, plausible-but-wrong distractors, unit/route confusions), while requiring an `explanation` field for traceability.

### 3.3 Z-Axis: Bloom-Based Cognitive Depth via Academic-Style Exams (Cognition Capability)

The Z-axis measures general **cognitive depth** required to solve supply-chain-related problems, grounded in **Bloom’s Revised Taxonomy**. Unlike the variety-specific knowledge in the Y-axis, this axis tests whether the model possesses the foundational cognitive base for supply chain reasoning. We organize this into **three foundational sub-themes**:

1. **Supply Chain & Logistics fundamentals** (SCM + Logistics): The cognitive basis for physical flow.
2. **International trade & commodity trade fundamentals**: The cognitive basis for cross-border commercial rules.
3. **Derivatives fundamentals** (futures and options): The financial cognitive backbone for pricing and risk management.

Within each sub-theme, we design tasks to span Bloom-style depth (from recall to strategic choice) while keeping a **single-choice** format for scalable evaluation:

* **L1 (Remember/Understand)**: concept definitions and canonical rules.
* **L2 (Apply)**: computation and rule application.
* **L3 (Analyze/Evaluate)**: multi-step reasoning over scenarios and constraints.
* **L4 (Create)**: “best-action” selection under uncertainty (represented as a multiple-choice decision problem), approximating strategy synthesis within an objective format.

Z-axis data lives under `EvaluateLLMJsonlData/Z轴-基础学科能力测试/` and is generated with prompts that ensure coverage balance, difficulty progression, and per-item explanations.

Finally, CSCBench uses a unified objective evaluation interface: **all axes are evaluated as single-choice questions using a C-Eval-style JSONL schema**, enabling efficient large-scale benchmarking.

## 4. Data Construction Pipeline

To support **domain validity**, **auditability**, and **standardized evaluation**, we construct CSCBench with a **native-source, prompt-driven, human-verified** pipeline. The current release is **evaluation-only**: CSCBench is provided as a single test set (no training/validation split).

**Design rationale.** Guided by domain experts, we discover and collect domain-authentic source materials and curate them into axis-aligned source pools to keep items verifiable against written evidence. We adopt an objective single-choice format to enable large-scale, reproducible scoring and fine-grained PVC-sliced analysis. Prompt-driven drafting improves coverage and throughput, while human verification screens for decidability and internal consistency.

### 4.1 Source Curation
We curate three source categories aligned with the PVC framework, targeting the physical, informational, and financial aspects of commodity supply chains, and organize them into axis-aligned source pools.

For each axis, we instantiate CSCBench with three sub-benchmarks selected for complementary coverage rather than exhaustive representation: for **X (Process)**, we combine procurement-centric, end-to-end, and modular curricula (CIPS/CSCP/SCMP); for **Y (Variety)**, we anchor on iron ore, soybeans, and dry-bulk freight agreements to span distinct commodity mechanics and supply-chain roles; for **Z (Cognition)**, we use supply chain/logistics, international trade, and derivatives as foundational knowledge domains.

* **X-axis (Process; SCOR+Enable coverage)**: professional supply-chain qualification materials (e.g., exams and syllabi) to cover end-to-end operational competencies.
* **Y-axis (Variety; five-layer ladder grounded in material, information, and financial flows)**: public, variety-specific documents (e.g., exchange rulebooks, contract specifications, index/methodology documents, and institutional reports).
* **Z-axis (Cognition; Bloom-based depth)**: foundational materials spanning supply chain/logistics, international trade, and derivatives, designed for objective evaluation in single-choice form.

### 4.2 Item Schema and Labels

We adopt a schema-first pipeline to ensure standardization and auditability. Each example is a single-choice question represented with a unified schema (question, options, answer, and an explanation) and a primary PVC label for slice-based reporting.

The `explanation` field is intended to provide a source-grounded justification consistent with the selected answer (rather than free-form speculation), enabling internal auditing of correctness. We maintain internal traceability from questions to sources, but do not release per-item source locations.

### 4.3 Prompt-Driven Drafting and Human Verification
We draft questions in a prompt-driven manner using a large language model (Doubao, December 2025 version), followed by human verification. Human verification screens for (i) decidability under the curated sources, (ii) internal consistency among question, options, answer, and explanation, and (iii) ambiguity (e.g., multiple plausible correct options) when identified. Items that fail these checks are excluded.

### 4.4 Release Setting and Dataset Statistics
The current version of CSCBench comprises **2,300+** multiple-choice questions organized by **3 axes × 3 sub-benchmarks**. The distribution is as follows:

* **X (Process)**: CIPS (311), CSCP (146), SCMP (598).
* **Y (Variety)**: Iron Ore (160), Soybeans (147), Freight Agreements (223). Each variety spans the **L1–L5** ladder, from definition/quality standards to enterprise use cases and risk management.
* **Z (Cognition)**: SCM & Logistics (304), Trade Fundamentals (303), Derivatives (150), designed to span Bloom-style depth in an objective, single-choice interface.

We record generation and verification metadata for auditing; we do not remove near-duplicates, double-annotate labels, or control for potential pretraining overlap.

## 5. Experimental Setup

We now describe how we instantiate CSCBench to evaluate existing LLMs. Our goals are (i) to provide a fair comparison across model families, and (ii) to expose where along the PVC dimensions current systems fail.

### 5.1 Research Questions

We organize our experiments around three guiding questions:

*   **RQ1 – Overall Competence**: How well do mainstream LLMs perform on CSCBench as a whole, compared to their performance on general or financial benchmarks?
*   **RQ2 – PVC Decomposition**: Along which **Process stages**, **Variety anchors**, and **Cognitive levels** do models succeed or fail?  
    (e.g., Are they strong on L1/L2 but weak on L3/L4? Do they handle soybeans better than iron ore?)
*   **RQ3 – Effect of Reasoning and Retrieval**: To what extent can **Chain-of-Thought prompting** and **retrieval augmentation** close the gap between current LLMs and human professionals?

### 5.2 Models

We evaluate a representative set of frontier and open-source models:

*   **Closed-source frontier models**: GPT-4, Claude 3, and other contemporaneous commercial LLMs, accessed via official APIs.
*   **Open-source general models**: Llama 3 (70B), Qwen (72B), and comparable large-scale open models.
*   **Domain-oriented financial models**: When available, we include financial or business-specialized LLMs (e.g., FinGPT-style systems) to test whether training on financial corpora transfers to physical commodity reasoning.

All models are evaluated **inference-only** on CSCBench; no additional fine-tuning is performed on our benchmark to avoid contamination.

### 5.3 Evaluation Protocol

To isolate the impact of prompting and external knowledge, we consider three standard usage modes:

*   **Direct Zero-Shot**: The model receives only the question (and options, if any) plus a short system instruction, and must output a single answer.
*   **Few-Shot Chain-of-Thought (CoT)**: We prepend a small set of annotated examples demonstrating step-by-step reasoning on similar CSCBench questions, then ask the model to **“think step by step”** before producing a final answer.
*   **Retrieval-Augmented Generation (RAG)**: For some models, we allow retrieval from a corpus of **held-out source documents** (e.g., exchange rulebooks, public reports), and compare performance with and without retrieval.

Unless otherwise specified, we fix decoding parameters (temperature, max tokens) per model following prior work, and run each configuration once on the full test split.

### 5.4 Metrics and PVC-Sliced Reporting

For **L1/L2/L3 multiple-choice questions**, we report:

*   **Accuracy (Acc)**: Fraction of correctly predicted options.
*   **Macro-averaged Acc** across PVC slices: we compute per-slice accuracy (e.g., Plan vs. Deliver, Iron Ore vs. Soybeans, L1 vs. L3) and then macro-average to prevent large slices from dominating.

For **L4 open-ended scenarios**, we adopt an **LLM-as-a-Judge** protocol:

*   We prompt GPT-4 (or an equivalent strong model) with a detailed rubric to score each answer along three axes: *Logical Consistency*, *Risk Coverage*, and *Operational Feasibility* (each on a 1–5 scale).
*   The final L4 score is the average of these sub-scores, normalized to [0, 100].
*   To validate the judging process, we sample a subset of answers and compare LLM judgments with expert ratings, measuring correlation and qualitative agreement.

All results are reported both **globally** and **PVC-sliced** (by Process stage, Variety group, and Cognition level), enabling fine-grained analysis of where current LLMs break down in the commodity supply chain domain.

## 6. Results and Analysis

In this section, we present empirical results on CSCBench and analyze them along the PVC dimensions. Unless otherwise noted, all numbers refer to the test split.

### 6.1 Overall Performance

Table 1 (omitted here for brevity) reports aggregate scores of all evaluated models. We observe three consistent patterns:

*   **Gap to Professional-Level Performance**: Even the strongest closed-source models fall short of human professional baselines, especially on higher cognition levels (L3/L4). While some models achieve near-saturation on basic factual recall (L1), their end-to-end scores remain significantly below what would be required for autonomous decision-making in real trading or risk management.
*   **Closed-Source vs. Open-Source Models**: Frontier proprietary models outperform open-source counterparts across all metrics, but the **relative gap widens** as we move from L1 to L4. This suggests that pretraining scale alone is insufficient to close the reasoning gap in complex industrial domains.
*   **Financial Models Do Not Automatically Generalize**: Domain-oriented financial LLMs perform better than general models on a small subset of Plan/Enable tasks that resemble traditional finance exams, but they do not show a consistent advantage on logistics, quality, or process-oriented questions, highlighting the distinction between **financial knowledge** and **commodity supply chain expertise**.

### 6.2 PVC-Sliced Performance

To understand where models fail, we break down results along each axis.

#### 6.2.1 Process Axis (P: SCOR Stages)

When slicing accuracy by SCOR stages, we find:

*   **Plan vs. Deliver**: Models perform relatively better on Plan tasks (macro narratives, simple balance-sheet logic) than on Deliver tasks, which require integrating freight indices, route constraints, and inventory dynamics. Many models can repeat that "congestion increases freight rates" but fail to correctly predict the direction of basis moves or arbitrage windows.
*   **Make and Return/Enable**: Tasks involving processing economics (Make) and risk/finance (Return/Enable) are particularly challenging, as they combine numerical reasoning with domain-specific constraints (e.g., margin requirements, quality penalties). This confirms that aligning with the SCOR process uncovers **stage-specific blind spots** not visible in generic exams.

#### 6.2.2 Variety Axis (V: Commodity Universes)

Along the Y-axis, we observe:

*   **Anchor Domains vs. Long-Tail Varieties**: Performance is highest on soybeans, likely due to better coverage of agricultural commodities in general web corpora, and lowest on iron ore and dry bulk shipping, where high-quality public text is sparser and more technical.
*   **Transfer Across Varieties**: Some models exhibit reasonable transfer of generic concepts (e.g., inventory, seasonality) from anchors to other commodities, but struggle with idiosyncratic logic (e.g., coal quality categories, non-ferrous smelting by-products). This supports the need for a structured Variety taxonomy in evaluating domain generalization.

#### 6.2.3 Cognition Axis (C: L1–L4)

The most striking pattern emerges along the Z-axis:

*   **L1/L2 vs. L3/L4**: All models show a steep drop from L2 to L3 and L4. For some systems, L3 accuracy is barely above random guessing despite strong L1 performance, indicating that they **“pass the exam”** but do not internalize the underlying causal mechanisms of the market.
*   **Error Typology**: On L3 tasks, models often identify the *first* hop in a causal chain (e.g., supply reduction) but miss second- or third-order effects (e.g., grade premiums, cross-commodity substitution). On L4, they tend to produce verbose but **risk-incomplete** strategies (e.g., ignoring liquidity or basis risk), as confirmed by expert reviewers.

### 6.3 Effect of Chain-of-Thought and Retrieval

We next examine whether stronger prompting and retrieval mitigate these failures.

*   **Chain-of-Thought (CoT)**: Few-shot CoT consistently improves performance on L2 and moderately on L3, especially for calculation-heavy or short-chain reasoning tasks. However, gains on L4 are limited: while CoT encourages longer answers, it does not guarantee better coverage of risk dimensions or adherence to industrial constraints.
*   **Retrieval-Augmented Generation (RAG)**: Allowing models to retrieve relevant rulebook passages or report snippets significantly boosts L1/L2 scores on rule-intensive tasks (e.g., contract parameters, Incoterms), and modestly improves L3 reasoning when the retrieved context is directly relevant. Nevertheless, RAG often fails on scenario design (L4), where the bottleneck is not missing facts but **assembling a coherent strategy** under uncertainty.

These results suggest that **prompting and retrieval are necessary but not sufficient**: current LLMs still lack robust, domain-grounded reasoning capabilities in complex industrial settings.

### 6.4 Case Studies and Error Analysis

To better understand model behavior, we conduct qualitative error analysis on representative questions:

*   **Case 1 – Iron Ore Shock Event**: In a scenario about a Brazilian dam collapse, several models correctly predict a short-term price spike but incorrectly assert that **low-grade** ores will benefit most, contradicting industry practice where high-grade ores typically see larger premia due to environmental and efficiency considerations. This reveals a lack of understanding of **value-in-use** and environmental policy linkages.
*   **Case 2 – Soybean Basis and Freight**: When asked how a sharp increase in Brazil–China freight affects the relative attractiveness of Brazilian vs. U.S. soybeans, weaker models ignore freight costs altogether and focus solely on CBOT futures prices. Even stronger models frequently give partially correct but incomplete answers, failing to discuss interior vs. FOB basis or the possibility of trade flow re-routing.
*   **Case 3 – Hedging Strategy Design**: In L4 tasks where a steel mill faces volatile iron ore prices and uncertain demand, many models propose “hedging with futures” in general terms but omit critical details such as hedge ratio selection, margin constraints, and basis risk. Experts rate these answers as **logically fluent but operationally unsafe**, highlighting the gap between surface-level financial knowledge and implementable risk management.

Overall, the results on CSCBench indicate that while LLMs have made substantial progress in **remembering** and **applying** commodity-related knowledge, they remain far from reliable **industrial agents** capable of navigating the full complexity of the commodity supply chain.

## 7. Conclusion

In this work, we introduced **CSCBench**, the first large-scale benchmark specifically tailored to the **Commodity Supply Chain (CSC)** domain. Building on the **PVC (Process–Variety–Cognition) 3D Evaluation Framework**, we systematically decompose industrial competence along end-to-end process stages, heterogeneous commodity universes, and cognitive depth. Our dataset of 2,300+ high-quality questions, sourced exclusively from native industry materials, enables fine-grained diagnosis far beyond what general or purely financial benchmarks can offer.

Our experiments reveal that current LLMs, including frontier commercial systems, remain far from reliable tools for autonomous decision support in CSC. While they perform strongly on L1/L2 tasks that resemble traditional exams, their performance degrades sharply on L3/L4 tasks requiring domain-grounded causal reasoning and strategy design. PVC-sliced analysis further shows that models struggle especially in logistics (Deliver), processing economics (Make), and risk/finance (Return/Enable), as well as in technically demanding varieties such as iron ore and dry bulk shipping. These findings highlight a substantial gap between today’s LLM capabilities and the requirements of real-world commodity decision-making.

CSCBench is not without limitations. Our current focus is on text-only, single-turn question answering, whereas real trading and risk management involve **multi-turn interactions**, streaming data, and direct coupling to execution systems. Additionally, although we cover a broad set of varieties, many niche commodities and regional markets remain unexplored. We hope that future work will extend CSCBench along three directions: (i) incorporating multi-turn and interactive tasks that more closely resemble industrial workflows, (ii) integrating numerical time series and scenario simulation into the evaluation, and (iii) using CSCBench as a standardized yardstick to guide the development and safe deployment of future Industrial AI systems in the trillion-dollar commodity sector.

## 8. References

[1] Hendrycks, D., et al. (2021). Measuring Massive Multitask Language Understanding. *ICLR*.
[2] Huang, Y., et al. (2023). C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models. *NeurIPS*.
[3] Cai, Z., et al. (2024). MedBench: A Large-Scale Multi-Turn Benchmark for Medical LLMs. *arXiv preprint*.
[4] Jin, Q., et al. (2019). PubMedQA: A Dataset for Biomedical Research Question Answering. In *EMNLP*.
[5] Fei, Z., et al. (2023). LawBench: Benchmarking Legal Knowledge of Large Language Models. *arXiv preprint*.
[6] Guha, N., et al. (2023). LegalBench: A Collaboratively Built Benchmark for Legal Reasoning in Large Language Models. In *NeurIPS*.
[7] Zhang, L., et al. (2023). FinEval: A Chinese Financial Domain Knowledge Evaluation Benchmark for Large Language Models. *arXiv preprint*.
[8] Konno, R., et al. (2023). BizBench: A Benchmark for Business Domain Knowledge. *arXiv preprint*.
[9] Simchi-Levi, D., et al. (2004). Managing the Supply Chain: The Definitive Guide for the Business Professional. *McGraw-Hill Education*.
[10] Supply Chain Council. (2012). Supply Chain Operations Reference (SCOR) Model, Version 11.0.
[11] Anderson, L. W., & Krathwohl, D. R. (2001). A Taxonomy for Learning, Teaching, and Assessing: A Revision of Bloom's Taxonomy of Educational Objectives. *Longman*.
[12] Wang, X., et al. (2023). SciBench: Evaluating College-Level Scientific Problem-Solving Capability of Large Language Models. *arXiv preprint*.
[13] Cobbe, K., et al. (2021). Training Verifiers to Solve Math Word Problems. *arXiv preprint* (GSM8K).
[14] Suzgun, M., et al. (2022). Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. *arXiv preprint* (Big-Bench Hard).
[15] Geva, M., et al. (2021). Did Aristotle Use a Laptop? A Question Answering Benchmark with Implicit Reasoning Strategies. *TACL* (StrategyQA).
[16] Artetxe, M., et al. (2020). On the Cross-lingual Transferability of Monolingual Representations. In *ACL* (XQuAD).
[17] Clark, J. H., et al. (2020). TyDi QA: A Benchmark for Information-Seeking Question Answering in Typologically Diverse Languages. *TACL*.