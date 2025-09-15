# AI-Recomender

## Requirements

- [Python **3.12**](https://www.python.org/downloads/release/python-3120/)
- [Conda]( https://docs.conda.io/projects/conda/en/stable/user-guide/install/index.html)

## Setup

1. Make Virtual Environment:

```bash
conda create -n mi_entorno
conda activate mi_entorno
```

2. Install Dependencies:

```bash
pip install -r requirements.txt
```

## Git Workflow – Branch Structure

This project uses a multi-branch workflow for the development of the TFM:

### Branch Structure

```
Master ──────────────────────────────────────→ (Production)
    \
     \ Release (develop_tfm) ─────────────────→ (Main development)
          \
           \ Feature/tfm_gdl ─────────────────→ (Individual development)
```

### Main Branches:

- **`master`**: Production branch (stable code)
- **`develop_tfm`**: Main development branch (Release)
- **`feature/tfm_gdl`**: Individual development branch (GERALD DORNEVAL)

### Commands for Working with Branches

#### 1. Switch to the main development branch:
```bash
git checkout develop_tfm
```

#### 2. Create and switch to a personal feature branch:
```bash
git checkout -b feature/tfm_gdl  # personal development branch
```

#### 3. Integrate feature changes into development:
```bash
# Add changes to the staging area
git add .

# Commit with a descriptive message
git commit -m "description of the change"

# Push the feature branch to the remote repository
git push -u origin feature/your-branch

# Create a Pull Request on GitHub:
# 1. Go to https://github.com/UCM-TFM/ai-recomender
# 2. Open a Pull Request from your feature branch into develop_tfm
# 3. Request a code review
# 4. Once approved, merge through GitHub
```
### Important Notes:

- Always pull before you start working: git pull origin <branch>
- Make frequent commits with clear messages
- **Use Pull Requests:** Never merge directly — always create a PR for code review
- Test your code before pushing and opening a PR
- Feature branches can remain active for ongoing development
- Delete feature branches after a successful merge (optional)

## Arquitecture

### Module 2 – Sentiment Analysis (ABSA)
This module is part of the Master’s Final Project: AI-Powered Tourist Recommender Agent, focused on analyzing tourist reviews using Aspect-Based Sentiment Analysis (ABSA).

### Overview
- Data source: Google Maps reviews (~24,964 places, up to 125k reviews).
- Scope: 50 provinces and 9 categories (e.g., Gastronomy, Culture, Nature).
- Predefined aspects per category (stored in JSON).
- Preprocessing: text cleaning, accent/emoji removal, language filtering (ES/EN), deduplication.
- Sentiment analysis with HuggingFace transformers (positive/negative/neutral).
- Only results with confidence ≥ 0.85 are stored.

### Structure
```bash
├── 02_sentiment_analysis/
│ ├── notebooks/
│ └── src/
```

### Storage
Cleaned data and results are stored in MongoDB, ready for integration with other modules.

### Key Output
- ~25k places processed.
- 9 categories × ~10 aspects each.
- Reliable aspect-level sentiment for downstream use in the Recommender Agent.
