# AI-Powered Tourist Recommender Agent

AI-Powered Tourist Recommender Agent is a modular system designed to **analyze, predict and recommend tourist destinations** in Spain.  
Its goal is to provide **personalized travel suggestions** while promoting a more sustainable distribution of tourism across regions.

## Overview
The system combines:
- **Demand Forecasting** → Anticipates tourist occupancy by province.  
- **Sentiment Analysis (ABSA)** → Extracts insights from 100k+ Google Maps reviews, identifying the reasons behind user opinions.  
- **External Data** → Integrates weather history (AEMET) and official events (Wikipedia/Wikidata).  
- **Conversational Agent** → Provides real-time recommendations via Telegram.  


## System Architecture

The project is structured into four main modules:

1. **Forecasting – Tourist Demand**  
   - Predicts occupancy at the provincial level.  
   - Models: ARIMA, SARIMA, Prophet.  
   - Data source: INE (Instituto Nacional de Estadística).

2. **Sentiment Analysis – Tourist Reviews (ABSA)**  
   - 24,964 establishments, 106,669 reviews analyzed.  
   - Model: `yangheng/deberta-v3-base-absa-v1.1` [HuggingFace](https://huggingface.co/yangheng/deberta-v3-base-absa-v1.1).  
   - Identifies specific aspects (service, price, food quality, accessibility).  
   - Data source: Google Places API.

3. **External Data – Weather & Events**  
   - Weather history: AEMET Open Data (10 years, 113k records).  
   - Events: Wikipedia + Wikidata, categorized with NLP (`facebook/bart-large-mnli`).  

4. **Conversational Agent (Deliverable)**  
   - Implemented with **FastAPI** + **python-telegram-bot**.  
   - Connects directly to MongoDB and integrates all modules.  
   - Provides tailored recommendations in real time via Telegram.  

## 📂 Repository Structure

```bash
project-root/
│
├── 01_forecasting/           # Forecasting models
├── 02_sentiment_analysis/    # ABSA for tourist reviews
├── 03_external_data/         # Weather and events
├── 04_deliverable/           # Final product (Telegram agent)
├── docs/                     # Additional documentation
├── utils/                    # Shared functions
│
├── config.py
├── requirements.txt
├── README.md                 
└── .gitignore
```

## Installation & Setup

- [Python **3.12**](https://www.python.org/downloads/release/python-3120/)
- [Conda]( https://docs.conda.io/projects/conda/en/stable/user-guide/install/index.html)

### Quickstart

1. Make Virtual Environment:

```bash
conda create -n ai_recommender python=3.10
conda activate ai_recommender
```

2. Install Dependencies:

```bash
pip install -r requirements.txt
```

## Data Sources

- Tourist Occupancy History: INE
- Tourist Reviews: Google Places API (Google Maps)
- Official Events: Wikipedia, Wikidata
- Weather History: AEMET
- Provinces & Codes: INE

## 📑 Licenses & Attribution

This project makes use of the model 
[yangheng/deberta-v3-base-absa-v1.1](https://huggingface.co/yangheng/deberta-v3-base-absa-v1.1), 
available on Hugging Face.  
The model is released under the **MIT License** and is built upon Microsoft’s DeBERTa-v3 architecture.  
