Serial Number

Name

Keywords

Release Time

Link

Description (resource type, LLM application scenario, applicable commodity category, supply chain link, core advantage for LLM tasks; availability: open-source license, download availability, data update frequency)

1

Amazon Chronos (Time Series Foundation Models)

time-series forecasting; foundation model; probabilistic; Apache-2.0

2024

https://github.com/amazon-science/chronos-forecasting

Model. LLM-style transformer forecaster usable for commodity demand/price forecasting; Energy (crude oil, coal), Metals (copper, iron ore), Agriculture (corn, soybeans); Procurement/Sales planning. Advantage: zero-shot/finetune-ready probabilistic forecasts. Availability: Apache-2.0; official GitHub; active updates (2024–).

2

Time-LLM (THUML)

LLM for time series; adapter; forecasting; Apache-2.0

2023

https://github.com/THUML/Time-LLM

Model. Uses pretrained LLMs with adapters for time-series forecasting of commodity prices and demand; Energy/Metals/Agriculture; Procurement/Sales. Advantage: leverage language priors for time series with lightweight finetuning. Availability: Apache-2.0; official GitHub; updated in 2023–2024.

3

FinGPT (AI4Finance-Foundation)

financial LLM; RAG; market forecasting; Apache-2.0

2023

https://github.com/AI4Finance-Foundation/FinGPT

Model. Open LLM stack for finance adaptable to commodities (news-driven price/risk signals); Energy/Metals/Agriculture; Procurement/Sales/Risk. Advantage: commodity news RAG + finetuning recipes. Availability: Apache-2.0; official GitHub; frequent updates.

4

Qwen-VL (Multimodal)

vision-language; inventory monitoring; anomaly detection; Apache-style

2023

https://github.com/QwenLM/Qwen-VL

Model. LVLM for warehouse/yard visual monitoring (stockpile measurement, damage detection); Cross-commodity; Warehousing/Logistics. Advantage: strong OCR/vision-text for multimodal LLM pipelines. Availability: official GitHub; open license (see repo); active.

5

CVRPLIB (Vehicle Routing Problem Instances)

logistics optimization; VRP benchmark; academic

2001–ongoing

http://vrp.atd-lab.inf.puc-rio.br/index.php/en/

Benchmark. Logistics scheduling for bulk haulage (trucks/last-mile to ports); Cross-commodity; Logistics/Distribution. Advantage: standard VRP/VRPTW/MDVRP sets for LLM+solver hybrids. Availability: academic site (PUC-Rio); free to download; static/periodic additions.

6

OR-Library: Transportation and Routing Sets

operations research; benchmarks; academic

1990–ongoing

http://people.brunel.ac.uk/~mastjjb/jeb/info.html

Benchmark. Classic routing/transport datasets (e.g., capacitated VRP) for logistics optimization; Cross-commodity; Logistics. Advantage: lightweight, reproducible baselines to pair with LLM planning/repair. Availability: academic site; free download; static.

7

Monash Time Series Forecasting Repository

time-series datasets; forecasting; academic; MIT (code)

2020–ongoing

https://forecastingdata.org/

Benchmark/Data hub. Curated forecasting datasets (economics/commodities where available) for LLM/transformer forecasters; Energy/Metals/Agriculture; Procurement/Sales. Advantage: unified formats, splits, and evaluation for LLM-based forecasting. Availability: academic portal; open access; datasets updated periodically (per source).

8

WTI Crude Oil Prices (Kaggle)

WTI; crude oil; daily prices; CC0

2017 (first publish); ongoing snapshots

https://www.kaggle.com/datasets/texasdave/wti-crude-oil-prices-2010-2024

Dataset. WTI spot/daily series for demand/price forecasting and risk signals; Energy: crude oil; Procurement/Sales. Advantage: clean daily series for quick LLM+chronos/time-LLM finetune. Availability: Kaggle; License: CC0; updates as snapshots by maintainer.

9

Brent Crude Oil Prices (Kaggle)

Brent; crude oil; daily prices; CC0

2017 (first publish); ongoing snapshots

https://www.kaggle.com/datasets/yoein/brent-crude-oil-prices

Dataset. Brent spot/daily series; Energy: crude oil; Procurement/Sales. Advantage: complements WTI for spread modeling with LLM-based forecasting. Availability: Kaggle; License: CC0; snapshot updates.

10

Baltic Dry Index (BDI) (Kaggle)

shipping index; dry bulk; logistics; CC0

2019 (first publish); ongoing snapshots

https://www.kaggle.com/datasets/erdemtaha/baltic-dry-index

Dataset/Benchmark. Logistics capacity proxy for iron ore/coal/grain shipping; Cross-commodity; Logistics/Risk. Advantage: macro logistics factor for LLM risk early warning and routing cost models. Availability: Kaggle; License: CC0; snapshot updates.

11

Iron Ore Price Series (Kaggle)

iron ore; price; Dalian/SGX; CC0

2019 (first publish); ongoing snapshots

https://www.kaggle.com/datasets/antoinek/iron-ore-prices

Dataset. Iron ore benchmark price series; Metals: iron ore; Procurement/Sales. Advantage: direct input for LLM forecasting and hedging scenario generation. Availability: Kaggle; License: CC0; snapshot updates.

12

Copper (LME) Cash Price (Kaggle)

copper; LME; price; CC BY 4.0 / CC0 (varies)

2018 (first publish); ongoing snapshots

https://www.kaggle.com/datasets/flaregil/copper-prices

Dataset. LME copper cash/3M prices; Metals: copper; Procurement/Sales. Advantage: metals time series for LLM forecasting and cross-commodity modeling. Availability: Kaggle; License displayed on dataset page; snapshot updates.

13

Global Coal Production and Consumption (Kaggle, OWID)

coal; production; consumption; CC BY 4.0

2020 (first publish); ongoing

https://www.kaggle.com/datasets/jorijnsmit/world-energy-statistics

Dataset. Country-level coal production/consumption; Energy: coal; Production/Procurement. Advantage: structured panel for LLM tabular reasoning and forecasting. Availability: Kaggle mirror of Our World in Data; CC BY 4.0; periodically updated upstream.

14

Corn Futures Historical Data (Kaggle)

corn; futures; CBOT; CC0/Other (varies)

2019 (first publish); snapshots

https://www.kaggle.com/datasets/borismarjanovic/price-volume-data-for-all-us-stocks-etfs

Dataset. Includes commodity futures series subsets usable for corn; Agriculture: corn; Procurement/Sales. Advantage: long horizon price series for LLM forecasting. Availability: Kaggle; check license on dataset; static snapshots.

15

Soybean Futures Historical Data (Kaggle)

soybeans; futures; CBOT; CC0/Other (varies)

2019 (first publish); snapshots

https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset

Dataset. Contains commodity-linked series usable for soybean analysis; Agriculture: soybeans; Procurement/Sales. Advantage: accessible time series for LLM fine-tuning baselines. Availability: Kaggle; license per dataset; static snapshots.

16

GDELT Events (Kaggle mirror)

news events; risk early warning; CC BY 4.0/ODC-By (varies)

2015–ongoing

https://www.kaggle.com/datasets/vikasg42/gdelt-21-events

Dataset. Global news events for supply risk signals (strikes, conflicts); Cross-commodity; Risk/Procurement/Logistics. Advantage: RAG corpus for LLM risk identification and recall metrics. Availability: Kaggle; open license indicated; updated by upstream daily; mirror snapshots.

17

ICEWS Events (Harvard Dataverse)

event data; geopolitical; academic repository

2019 (ICEWS 2019 release)

https://dataverse.harvard.edu/dataverse/icews

Dataset. Event dataset for geopolitical risk early warning feeding LLM classifiers; Cross-commodity; Risk. Advantage: structured event codes for supervised LLM fine-tuning. Availability: Harvard Dataverse; academic ToU; periodic releases.

18

USDA WASDE Report Text (Kaggle)

agriculture; WASDE; unstructured text; CC0/Other (varies)

2021 (first publish); snapshots

https://www.kaggle.com/datasets/akshatsharma/wasede-reports-dataset

Dataset. Monthly USDA WASDE text for crop supply/demand; Agriculture: corn/soybeans; Procurement/Sales/Risk. Advantage: domain RAG/captioning for LLMs and risk extraction. Availability: Kaggle; license on page; monthly upstream cadence; snapshots on Kaggle.

19

NeuralForecast (Nixtla)

time-series library; transformers; Apache-2.0

2022–ongoing

https://github.com/Nixtla/neuralforecast

Model/Toolkit. SOTA transformer and hybrid models (PatchTST, Informer) to pair with LLM pipelines; Cross-commodity; Procurement/Sales. Advantage: fast baselines and ensembles with LLM-generated covariates. Availability: Apache-2.0; official GitHub; active.

20

Chronos-Bolt (Amazon Science)

time-series; state space + transformer; Apache-2.0

2025

https://github.com/amazon-science/chronos-forecasting/tree/main/chronos-bolt

Model. Recent Chronos variant with high accuracy and speed for long-horizon commodity forecasting; Cross-commodity; Procurement/Sales. Advantage: strong zero-shot and few-shot. Availability: Apache-2.0; official GitHub; active.


