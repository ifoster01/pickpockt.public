# 🏈 NFL Moneyline Prediction Pipeline

A machine learning pipeline for predicting NFL game outcomes and analyzing betting profitability.

## 🚀 Quick Start

Run the complete pipeline with a single command from the `/nfl` directory:

```bash
cd preprocessing && python3 processing.py && python3 weather_processing.py && cd ../training && python3 train.py test && cd ../testing && python3 profit.py
```

## 📋 Step-by-Step Instructions

### 1. Data Preprocessing 📊
Navigate to `nfl/preprocessing`:
- **Process game data**: `python3 processing.py`
- **Process weather data**: `python3 weather_processing.py`

### 2. Model Training 🤖
Navigate to `nfl/training`:
- **Train the model**: `python3 train.py`
- 📈 **View feature analysis**: Check `nfl/training/analysis/` for SHAP plots and insights

### 3. Testing & Analysis 💰
Navigate to `nfl/testing`:
- **Run profit analysis**: `python3 profit.py`
- 📊 **View profit analysis**: Check `nfl/testing/analysis/` for profit visualizations

## 📁 Project Structure

```
nfl/
├── data/
│   ├── predictions/     # Model predictions output
│   ├── processed/       # Cleaned datasets
│   └── raw/            # Raw NFL data and odds
├── models/             # Trained models (JSON format)
├── preprocessing/      # Data cleaning scripts
├── training/           # Model training pipeline
└── testing/            # Profit analysis and evaluation
```

## 🔧 Prerequisites

- Python 3.x
- Required packages (install via `pip install -r requirements.txt` if available)