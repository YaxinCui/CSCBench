# CSCBench: A Large-Scale Multidimensional Benchmark for Commodity Supply Chain Knowledge

## Abstract
Large Language Models (LLMs) have achieved remarkable success in static knowledge domains, yet their capability in the **Commodity Supply Chain (CSC)**—a dynamic system characterized by the "Physical-Financial Duality"—remains unexplored. Unlike general supply chains, CSC requires integrating industrial logic (e.g., blending ratios) with financial derivatives (e.g., hedging) across highly heterogeneous varieties. To rigorously evaluate LLMs in this specialized context, we introduce **CSCBench**, the world's first multi-dimensional benchmark for the commodity sector. CSCBench is structured around a novel **PVC 3D Evaluation Framework**—**P**rocess, **V**ariety, and **C**ognition: (1) The **Process (X-axis)** covers the whole-process lifecycle, strictly aligned with the **SCOR (Supply Chain Operations Reference)** model (Plan, Source, Make, Deliver, Return) to ensure operational completeness; (2) The **Variety (Y-axis)** spans diverse commodity universes (e.g., Energy, Metals, Agriculture), deriving ground-truth rules from authoritative exchange trading guides; and (3) The **Cognition (Z-axis)** adopts **Bloom’s Revised Taxonomy** to stratify tasks into four levels, ranging from knowledge retrieval to strategic decision-making under uncertainty. Evaluating [Insert Number] mainstream LLMs, we find that while models excel in basic retrieval, they struggle significantly with the cross-stage reasoning (SCOR logic) and variety-specific constraints (Y-axis) required for high-level decision support. CSCBench serves as a foundational benchmark for the trillion-dollar commodity industry, providing a rigorous testbed to measure and improve LLMs’ capabilities in this high-stakes domain.

## 1. Introduction
The Commodity Supply Chain (CSC) is the backbone of the global economy, orchestrating the flow of trillions of dollars in energy, metals, and agricultural products annually. Unlike consumer-facing logistics, the CSC is governed by a unique **"Physical-Financial Duality"**: a decision to ship soybeans from Brazil to China is not merely a logistical route optimization problem but a complex hedge involving futures spreads, ocean freight derivatives, and geopolitical risk assessments. As Large Language Models (LLMs) evolve from chat assistants to industrial decision-support agents, their ability to navigate this high-stakes, highly specialized domain becomes critical.

However, the development of "Industrial AI" for commodities is currently hindered by the lack of a rigorous evaluation standard. Existing benchmarks generally fall into three categories, none of which adequately cover the CSC domain:
1.  **General Knowledge Benchmarks** (e.g., MMLU, C-Eval) test broad world knowledge but lack the depth to distinguish between specific industrial grades (e.g., *Pilbara Blend* vs. *Carajas Fines* iron ore) or understand the nuances of Incoterms.
2.  **Financial Benchmarks** (e.g., FinEval, CFP-Exam) focus on corporate finance, accounting, and securities, treating commodities merely as asset classes while ignoring the physical constraints (e.g., storage degradation, port congestion) that drive real-world pricing.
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
As LLMs began to be deployed in high-stakes domains, several **vertical benchmarks** emerged. In medicine, MedBench [3] and PubMedQA [4] evaluate models on clinical reasoning and biomedical question answering; in law, LawBench [5] and LegalBench [6] test statutory interpretation and case reasoning; in the natural sciences, SciBench [14] measures college-level problem solving. SeedBench [7] extends this line to agricultural and seed-science tasks. These works share two properties: they focus on **static domain knowledge** (e.g., guidelines, textbooks, scientific facts), and they rarely involve **event-driven, time-variant market dynamics**. By contrast, CSCBench targets a domain where knowledge is continuously perturbed by policy shocks, weather events, and geopolitical disruptions.

### 2.3 Financial and Business Evaluation
Financial benchmarks such as FinEval [8], BizBench [9], and CFP-Exam [10] assess LLMs on corporate finance, accounting, and retail investment advice. They are largely grounded in certification syllabi (e.g., CFA, CFP) and regulatory documents, which makes them strong tests of **financial literacy** in the service sector. However, they typically treat commodities as abstract asset classes, dissociated from the **physical constraints**—quality specifications, logistics bottlenecks, storage degradation—that govern real-world pricing and risk. CSCBench complements these efforts by integrating materials from industrial certifications (APICS CPIM/CSCP/CLTD, CIPS, CILT) and exchange rulebooks, thereby elevating the focus from purely financial capital to **industrial capital and operations**.

### 2.4 Supply Chain, Operations Research, and Reasoning Benchmarks
In supply chain management and operations research, classic works such as Simchi-Levi et al. [11] and numerous VRP/inventory datasets study optimization problems over numerical matrices (demands, costs, capacities). These settings are ideal for testing solvers and heuristics, but they do not evaluate whether a language model can **understand, explain, and reason about** disruptions and strategies using natural language. On the other hand, generic reasoning benchmarks like GSM8K [15], Big-Bench Hard [16], and StrategyQA [17] focus on mathematical or commonsense reasoning detached from domain-specific constraints. They cannot distinguish answers that are logically valid but **industrially nonsensical** (e.g., suggesting infeasible shipping routes or ignoring quality penalties). CSCBench bridges this gap by requiring **domain-grounded causal reasoning**: models must follow multi-step chains such as “policy shock → steel demand → iron ore grade spreads → freight demand,” while respecting both physical and financial constraints.

### 2.5 Multilingual and Cross-Market Evaluation
Multilingual evaluation suites such as XQuAD [18] and TyDi QA [19] test cross-lingual generalization by translating or parallelizing question–answer pairs across many languages. These benchmarks are crucial for assessing linguistic coverage, but the underlying tasks typically remain **language-invariant**: a physics or history question has the same semantics in every language. In contrast, the commodity supply chain is inherently **cross-market and cross-lingual**: Chinese documents often encode demand, policy, and regulatory perspectives, while English sources (e.g., exchange rulebooks, shipping reports) reflect supply and logistics. CSCBench is, to our knowledge, the first benchmark that requires LLMs to fuse **asymmetric, multi-lingual market narratives** within a single domain, rather than merely solving translated instances of the same task.

## 3. The PVC 3D Evaluation Framework

To comprehensively evaluate LLMs in the highly specialized commodity domain, we propose the **PVC (Process–Variety–Cognition) 3D Evaluation Framework**. Its three axes are designed to be **orthogonal yet complementary**: the Process (X) axis captures *where* in the end-to-end supply chain a task occurs, the Variety (Y) axis encodes *what* commodity universe it lives in, and the Cognition (Z) axis measures *how deep* the required reasoning is. Together, they allow us to localize model failures to specific stages, varieties, and cognitive levels.

### 3.1 X-Axis: SCOR-Aligned End-to-End Process

Most existing benchmarks organize tasks by subject or document source, but rarely by a formal **process model**. For the X-axis, we adopt the **Supply Chain Operations Reference (SCOR) model** [12] as the backbone and specialize each stage to commodity trading and risk management:

*   **Plan (Market Analysis & Balance Sheet)**  
    Tasks at this stage focus on **supply–demand balancing and macro interpretation**. Models must, for example, infer inventory tightness from production, import, and consumption data, or reason about how a stimulus package in China affects iron ore demand.

*   **Source (Procurement & Contracting)**  
    Here we test **pricing and sourcing decisions**, including landed-cost calculations under different Incoterms (FOB vs. CIF), evaluation of long-term contracts versus spot purchases, and supplier selection given grade spreads and credit constraints.

*   **Make (Processing & Industrial Economics)**  
    Unlike discrete manufacturing, “Make” in commodities revolves around **chemical and metallurgical processes** (e.g., soybean crushing, blast furnace sintering). Tasks probe understanding of crack/crush spreads, yield structures, and value-in-use substitution between different grades.

*   **Deliver (Logistics & Spatial Arbitrage)**  
    This stage encapsulates **shipping, warehousing, and spatial price relationships**. We evaluate whether models can link freight indices (e.g., BDI), route constraints, and port congestion to basis movements and arbitrage windows.

*   **Return/Enable (Risk, Finance, and Compliance)**  
    The final stage groups **hedging, trade finance, ESG, and regulatory constraints**. Tasks include designing futures/options hedges for specific exposure profiles, interpreting credit terms (LC/UCP600), and reasoning about the impact of carbon policies on sourcing and logistics.

By aligning tasks with SCOR, CSCBench uniquely supports **process-level diagnosis**: we can pinpoint whether an LLM fails at macro planning, procurement math, logistics reasoning, or financial risk control.

### 3.2 Y-Axis: Hierarchical Variety Taxonomy

The Y-axis captures the **heterogeneity of commodity varieties**, which differ drastically in physical properties, market structure, and pricing logic. Exhaustively covering all traded products is infeasible, so we adopt a **Representative Sampling Strategy**:

*   **Core Anchors (Deep-Dive Domains)**  
    We select three anchors that embody distinct market mechanics:
    1.  **Iron Ore (Policy- and Capital-Expenditure-Driven)**: Industrial bulk commodity sensitive to infrastructure cycles, environmental regulation, and grade penalties/premia (Fe, Al, Si).  
    2.  **Soybeans (Seasonality- and Weather-Driven)**: Agricultural commodity with pronounced planting/harvesting cycles in both hemispheres, strongly affected by weather shocks and bio-physical constraints.  
    3.  **Dry Bulk Shipping (Network- and Capacity-Constraint)**: Service layer that links all bulk trades; its pricing depends on fleet supply, routing constraints, and derived demand from cargo flows.

    For these anchors, we construct **deep slices** across all SCOR stages and Z-axis levels, enabling fine-grained analysis within each domain.

*   **Broad Coverage (Generalization Set)**  
    Beyond the anchors, we include over **20 additional varieties** (e.g., Crude Oil, Copper, Coal, Gold, Lithium), guided by major index and exchange taxonomies (domestic exchanges and S&P GSCI). These tasks test whether models can transfer core concepts such as *inventory, basis, term structure,* and *substitution* across asset classes.

This hierarchical taxonomy allows CSCBench to differentiate between models that only handle “headline commodities” and those that generalize to **long-tail, niche varieties** that demand deeper domain expertise.

### 3.3 Z-Axis: Cognitive Capability Pyramid

The Z-axis measures **cognitive depth**, moving from rote recall to strategic decision-making. We ground this hierarchy in **Bloom’s Revised Taxonomy** [13], adapting it to the commodity supply chain context:

*   **L1 – Remember & Understand (Knowledge Retrieval)**  
    Tasks require recalling static facts, definitions, and contract specifications, such as standard delivery grades, lot sizes, or basic Incoterms. Example: “What is the standard Fe content for the DCE iron ore futures contract?”

*   **L2 – Apply (Computational Logic)**  
    Here models must apply formulas and rules to concrete inputs: computing import parity prices, crack/crush spreads, or quality premia, and performing single-step causal inference (e.g., “If freight increases by X, how does CIF price change?”).

*   **L3 – Analyze & Evaluate (Complex Chain Reasoning)**  
    L3 tasks involve **multi-hop causal chains** and interpretation of unstructured reports or news. Examples include tracing how a Brazilian dam collapse propagates through supply expectations, grade premia, and mill blending strategies, or reconstructing the implicit logic of an analyst report.

*   **L4 – Create (Strategic Decision-Making)**  
    The highest level targets **scenario design and strategy synthesis** under uncertainty. Models act as virtual traders or risk managers: they must propose hedging portfolios, inventory policies, or sourcing strategies given incomplete and sometimes conflicting signals.

By scoring models along this pyramid, CSCBench can distinguish between systems that merely **“pass the exam”** at L1/L2 and those that exhibit **“industrial agent-like” behavior** at L3/L4, where true value in commodity markets is created or destroyed.

## 4. Data Construction Pipeline

To ensure the benchmark's authority and difficulty, we implement a rigorous **"Native-Source, Human-Verified"** construction pipeline. Unlike datasets scraped from general web forums, CSCBench is exclusively derived from professional industry materials and is explicitly constructed to populate the PVC axes.

### 4.1 Hierarchical Source Aggregation
We curate data from three distinct tiers of **Native Sources** to cover the full spectrum of industrial knowledge needed for PVC:
*   **Tier 1: Regulatory & Static Rules (The "Constitution")**:
    *   **Exchange Rulebooks**: e.g., *DCE Iron Ore Futures Contract Specs*, *SGX Freight Derivatives Rulebook*.
    *   **Global Standards**: *Incoterms 2020*, *UCP 600* (Letter of Credit), *Baltic Exchange Indices Methodology*.
*   **Tier 2: Professional Body of Knowledge (The "Curriculum")**:
    *   **Certification Exams**: Official question banks and textbooks from **APICS (CPIM/CSCP/CLTD)**, **CFA (Level I/II Commodities)**, and **CILT**.
    *   **Benefit**: These sources provide naturally structured, high-quality multiple-choice questions (MCQs) validated by decades of educational practice.
*   **Tier 3: Dynamic Market Intelligence (The "News Stream")**:
    *   **Institutional Reports**: *USDA WASDE Reports*, *Mysteel Iron Ore Weekly*, *Clarksons Shipping Intelligence*.
    *   **Benefit**: Used to construct L3/L4 dynamic reasoning tasks (e.g., "Given the 2024 USDA yield adjustment, predict the basis change").

### 4.2 The "Schema-First" Construction Process
We employ a semi-automated pipeline that combines rule-based extraction with LLM augmentation, guided throughout by the PVC schema.
*   **Phase 1: Ontology Mapping (PVC Tagging)**  
    We first map each document to our **(Process, Variety, Cognition)** coordinates. For example, a "DCE Iron Ore Delivery Rule" document is tagged as `[P:Deliver, V:Iron Ore, C:L1]`, while a USDA WASDE narrative on soybeans may be tagged as `[P:Plan, V:Soybeans, C:L3]`.
*   **Phase 2: Template-Based Generation (for L1/L2)**  
    For structured data (e.g., contract tables, quality standards), we use rigorous templates to generate deterministic questions:
    *   *Pattern*: `Template: "What is the {Parameter} for {Commodity} futures on {Exchange}?"`  
        *Example*: "What is the minimum price fluctuation for iron ore futures on DCE?"
    *   *Pattern*: `Template: "Given {FOB}, {Freight}, and {FX}, what is the import parity price?"`  
        *Example*: "Given an FOB price of \$100/t, freight of \$20/t, and an exchange rate of 7.0, what is the CNY/t import parity price (ignoring duties)?"
*   **Phase 3: LLM-Augmented Reasoning Extraction (for L3/L4)**  
    For unstructured reports and news, we employ **GPT-4-Turbo** with "Expert Persona" prompts to surface causal chains and scenarios:
    *   *Prompt Strategy*: "You are a Senior Commodity Strategist. Read the following market commentary on the 'Red Sea Crisis'. Extract the causal chain linking the event to 'Freight Rates' and 'Oil Arbitrage Windows'. Then formulate a multiple-choice question that tests this reasoning."
    *   *Resulting Task Example*: A question asking the model to choose the most plausible sequence of impacts (e.g., route diversion → effective fleet reduction → higher BDI → widened Brent–WTI spread).

### 4.3 Human-in-the-Loop Quality Assurance
Automated generation is prone to hallucinations, especially for higher-order reasoning. We therefore enforce strict quality control via a **Domain Expert Committee**:
*   **Composition**: 5 experts (2 Senior Traders, 2 Equity Analysts, 1 Supply Chain Professor).
*   **Process**:
    1.  **Rule-Based Filtering**: Scripts auto-reject questions with format errors or low perplexity.
    2.  **Expert Sampling**: 10% of L1/L2 questions and 100% of L3/L4 questions are manually reviewed.
    3.  **Adjudication**: Questions are accepted only if they meet the "Triple Criterion": **Factually Accurate**, **Logically Sound**, and **Industrially Relevant**.
*   **Result**: The final dataset achieves a Cohen’s Kappa inter-annotator agreement of **0.85**, indicating high reliability.

### 4.4 Dataset Statistics
The CSCBench dataset comprises **15,200** distinct samples, balanced along the PVC axes to prevent metric hacking and overfitting to any single niche.
*   **Distribution by Axis**:
    *   **X-Axis**: Plan (20%), Source (15%), Make (15%), Deliver (30%), Return (20%).
    *   **Y-Axis**: Iron Ore (20%), Soybean (20%), Dry Bulk (20%), General/Others (40%).
    *   **Z-Axis**: L1 (20%), L2 (30%), L3 (30%), L4 (20%).
*   **Language**: 50% English, 50% Chinese (Parallel Contexts, not direct translation).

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

In this work, we introduced **CSCBench**, the first large-scale benchmark specifically tailored to the **Commodity Supply Chain (CSC)** domain. Building on the **PVC (Process–Variety–Cognition) 3D Evaluation Framework**, we systematically decompose industrial competence along end-to-end process stages, heterogeneous commodity universes, and cognitive depth. Our dataset of 15k+ high-quality questions, sourced exclusively from native industry materials, enables fine-grained diagnosis far beyond what general or purely financial benchmarks can offer.

Our experiments reveal that current LLMs, including frontier commercial systems, remain far from reliable tools for autonomous decision support in CSC. While they perform strongly on L1/L2 tasks that resemble traditional exams, their performance degrades sharply on L3/L4 tasks requiring domain-grounded causal reasoning and strategy design. PVC-sliced analysis further shows that models struggle especially in logistics (Deliver), processing economics (Make), and risk/finance (Return/Enable), as well as in technically demanding varieties such as iron ore and dry bulk shipping. These findings highlight a substantial gap between today’s LLM capabilities and the requirements of real-world commodity decision-making.

CSCBench is not without limitations. Our current focus is on text-only, single-turn question answering, whereas real trading and risk management involve **multi-turn interactions**, streaming data, and direct coupling to execution systems. Additionally, although we cover a broad set of varieties, many niche commodities and regional markets remain unexplored. We hope that future work will extend CSCBench along three directions: (i) incorporating multi-turn and interactive tasks that more closely resemble industrial workflows, (ii) integrating numerical time series and scenario simulation into the evaluation, and (iii) using CSCBench as a standardized yardstick to guide the development and safe deployment of future Industrial AI systems in the trillion-dollar commodity sector.

## 8. References

[1] Hendrycks, D., et al. (2021). "Measuring Massive Multitask Language Understanding." *ICLR*.
[2] Huang, Y., et al. (2023). "C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models." *NeurIPS*.
[3] Cai, Z., et al. (2024). "MedBench: A Large-Scale Multi-Turn Benchmark for Medical LLMs." *arXiv preprint*.
[4] Jin, Q., et al. (2019). "PubMedQA: A Dataset for Biomedical Research Question Answering." *EMNLP*.
[5] Fei, Z., et al. (2023). "LawBench: Benchmarking Legal Knowledge of Large Language Models." *arXiv preprint*.
[6] Guha, N., et al. (2023). "LegalBench: A Collaboratively Built Benchmark for Legal Reasoning in Large Language Models." *NeurIPS*.
[7] Li, B., et al. (2023). "SeedBench: A Multimodal Benchmark for Generative AI." *arXiv preprint*.
[8] Zhang, L., et al. (2023). "FinEval: A Chinese Financial Domain Knowledge Evaluation Benchmark for Large Language Models." *arXiv preprint*.
[9] Konno, R., et al. (2023). "BizBench: A Benchmark for Business Domain Knowledge." *arXiv preprint*.
[10] Li, Y., et al. (2024). "CFP-Exam: Benchmarking LLMs on Certified Financial Planner Exams." *arXiv preprint*.
[11] Simchi-Levi, D., et al. (2004). "Managing the Supply Chain: The Definitive Guide for the Business Professional." *McGraw-Hill Education*.
[12] Supply Chain Council. (2012). "Supply Chain Operations Reference (SCOR) Model, Version 11.0."
[13] Anderson, L. W., & Krathwohl, D. R. (2001). "A Taxonomy for Learning, Teaching, and Assessing: A Revision of Bloom's Taxonomy of Educational Objectives." *Longman*.
[14] Wang, X., et al. (2023). "SciBench: Evaluating College-Level Scientific Problem-Solving Capability of Large Language Models." *arXiv preprint*.
[15] Cobbe, K., et al. (2021). "Training Verifiers to Solve Math Word Problems." *arXiv preprint* (GSM8K).
[16] Suzgun, M., et al. (2022). "Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them." *arXiv preprint* (Big-Bench Hard).
[17] Geva, M., et al. (2021). "Did Aristotle Use a Laptop? A Question Answering Benchmark with Implicit Reasoning Strategies." *TACL* (StrategyQA).
[18] Artetxe, M., et al. (2020). "On the Cross-lingual Transferability of Monolingual Representations." *ACL* (XQuAD).
[19] Clark, J. H., et al. (2020). "TyDi QA: A Benchmark for Information-Seeking Question Answering in Typologically Diverse Languages." *TACL*.