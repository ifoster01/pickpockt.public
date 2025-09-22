# 🏆 PickPocket Sports Predictions

A machine learning-powered sports prediction platform providing data-driven insights for NFL, UFC, and ATP events.

## 🎯 Live Predictions

Visit **[pickpockt.com](https://pickpockt.com)** for live sports event predictions across:
- **🏈 NFL** - Moneyline and spread predictions
- **🥊 UFC** - Fight outcome predictions
- **🎾 ATP** - Tennis match predictions

## 📊 About This Repository

This public repository contains the machine learning models and data processing pipelines used to generate sports predictions. Our approach combines:

- **Advanced ML Models**: XGBoost and ensemble methods optimized with Hyperopt
- **Comprehensive Feature Engineering**: Weather data, historical performance, and statistical analysis
- **Rigorous Backtesting**: Profit analysis and model validation
- **Explainable AI**: SHAP-based feature importance analysis

## 🏗️ Repository Structure

```
├── nfl/                    # NFL prediction pipeline
│   ├── data/              # Raw, processed, and prediction data
│   ├── models/            # Trained ML models
│   ├── preprocessing/     # Data cleaning and feature engineering
│   ├── training/          # Model training and optimization
│   └── testing/           # Backtesting and profit analysis
└── README.md
```

## 🚀 Quick Start

### NFL Predictions

Navigate to the `nfl/` directory and follow the setup instructions in the [NFL README](nfl/README.md).

```bash
cd nfl
# Follow the step-by-step instructions in nfl/README.md
```

## 🛠️ Technology Stack

- **Machine Learning**: XGBoost, scikit-learn
- **Optimization**: Hyperopt
- **Data Processing**: pandas
- **Model Explainability**: SHAP
- **Language**: Python 3.x

## 📈 Methodology

Our prediction models are built using:

1. **Data Collection**: Historical game data, odds, and environmental factors
2. **Feature Engineering**: Statistical analysis and domain-specific features
3. **Model Training**: Hyperparameter optimization with cross-validation
4. **Backtesting**: Rigorous testing against historical data
5. **Profit Analysis**: Risk-adjusted return metrics and betting strategy evaluation

## 🎯 Performance Goals

- Consistent long-term profitability across sports
- Transparent methodology with explainable predictions
- Regular model updates and performance monitoring

## 📝 License

This project is open-source for educational and research purposes. Commercial use of the prediction models requires separate licensing.

---

**Disclaimer**: Sports betting involves risk. These predictions are for informational purposes only and do not guarantee financial success.
