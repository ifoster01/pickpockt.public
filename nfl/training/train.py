import pandas as pd
import numpy as np
import xgboost as xgb
from hyperopt import fmin, tpe, hp, STATUS_OK, Trials
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import log_loss, accuracy_score
import sys
import shap
import matplotlib
import matplotlib.pyplot as plt
matplotlib.use('Agg')


# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# LOADING THE DATA
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
def load_data():
    # load data from the data folder
    data = pd.read_csv('../data/processed/moneyline_processed_data.csv')

    # convert the date column to the format YYYY-MM-DD, handling dates with time information
    data['date'] = pd.to_datetime(data['date'], format='mixed', utc=True)
    # Sort all data by date
    data = data.sort_values(by='date', ascending=True)

    # Use the last 15% of the data chronologically for testing
    test_size = int(len(data) * 0.15)
    testing_data = data[-test_size:].copy()
    training_data = data[:-test_size].copy()

    # getting the results from the data
    game_win = training_data['result']

    # Remove columns that would introduce data leakage
    game_data = training_data.drop([
        'result', 'team', 'opp', 'date', 'week',
        'player_odds', 'opponent_odds',
        'team_spread', 'opp_spread',
        'points', 'opponent_points'
    ], axis=1)

    # Split the data into X_train y_train X_test and y_test maintaining chronological order
    validation_size = int(len(game_data) * 0.15)
    X_train = game_data[:-validation_size]
    X_test = game_data[-validation_size:]
    y_train = game_win[:-validation_size]
    y_test = game_win[-validation_size:]

    # Print dataset sizes and class distributions (just for debugging)
    print(f"\nDataset Information:")
    print(f"Training set size: {len(X_train)}")
    print(f"Validation set size: {len(X_test)}")
    print(f"Testing set size: {len(testing_data)}")
    print(f"\nClass distribution in training set:")
    print(pd.Series(y_train).value_counts(normalize=True))
    print(f"\nClass distribution in validation set:")
    print(pd.Series(y_test).value_counts(normalize=True))
    print(f"\nTraining period: {training_data['date'].iloc[:-validation_size].min()} to {training_data['date'].iloc[:-validation_size].max()}")
    print(f"Validation period: {training_data['date'].iloc[-validation_size:].min()} to {training_data['date'].iloc[-validation_size:].max()}")
    print(f"Testing period: {testing_data['date'].min()} to {testing_data['date'].max()}")

    return X_train, X_test, y_train, y_test, training_data, testing_data

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# TRAINING THE MODEL
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
def train(X_train, X_test, y_train, y_test, training_data, use_test_model=False):
    # For testing a specific model that was already trained
    if use_test_model:
        xgb_model = xgb.XGBClassifier()
        xgb_model.load_model('../models/nfl_moneyline_model_test.json')
        return xgb_model

    # HYPERPARAMETER TUNING
    # Define the objective function for hyperparameter tuning
    def objective(space):
        dtrain = xgb.DMatrix(X_train, label=y_train, enable_categorical=True)
        dtest = xgb.DMatrix(X_test, label=y_test, enable_categorical=True)

        param = {
            'booster': 'gbtree',
            'objective': 'binary:logistic',  # for binary classification
            'eval_metric': 'logloss',
            'eta': space['eta'],
            'max_depth': int(space['max_depth']),
            'min_child_weight': space['min_child_weight'],
            'subsample': space['subsample'],
            'colsample_bytree': space['colsample_bytree']
        }

        num_round = 100
        evallist = [(dtrain, 'train'), (dtest, 'eval')]

        bst = xgb.train(param, dtrain, num_round, evals=evallist, early_stopping_rounds=100, verbose_eval=False)

        y_pred = bst.predict(dtest)
        loss = log_loss(y_test, y_pred)
        return {'loss': loss, 'status': STATUS_OK}


    # Define the hyperparameter space for optimization
    space = {
        'eta': hp.uniform('eta', 0.001, 0.5),
        'max_depth': hp.quniform('max_depth', 3, 10, 1),
        'min_child_weight': hp.quniform('min_child_weight', 1, 6, 1),
        'subsample': hp.uniform('subsample', 0.5, 1),
        'colsample_bytree': hp.uniform('colsample_bytree', 0.5, 1)
    }

    # Run Hyperopt for hyperparameter tuning
    trials = Trials()
    best = fmin(fn=objective, space=space, algo=tpe.suggest, max_evals=100, trials=trials)
    print(best)

    # Convert the best hyperparameters to the appropriate types
    best_params = {
        'booster': 'gbtree',
        'objective': 'binary:logistic',
        'eval_metric': 'logloss',
        'eta': best['eta'],
        'max_depth': int(best['max_depth']),
        'min_child_weight': best['min_child_weight'],
        'subsample': best['subsample'],
        'colsample_bytree': best['colsample_bytree']
    }

    # Create XGBClassifier with best parameters
    xgb_model = xgb.XGBClassifier(**best_params)

    # Perform time-based cross-validation with larger test size to ensure class balance
    tscv = TimeSeriesSplit(n_splits=3, gap=0, test_size=int(len(X_train) * 0.3))
    cv_scores = []

    print("\nPerforming time-series cross-validation...")
    for fold, (train_idx, val_idx) in enumerate(tscv.split(X_train)):
        X_fold_train, X_fold_val = X_train.iloc[train_idx], X_train.iloc[val_idx]
        y_fold_train, y_fold_val = y_train.iloc[train_idx], y_train.iloc[val_idx]
        
        # Print class distributions
        train_dist = np.bincount(y_fold_train) / len(y_fold_train)
        val_dist = np.bincount(y_fold_val) / len(y_fold_val)
        print(f"\nFold {fold + 1} class distributions:")
        print(f"Training: {train_dist}")
        print(f"Validation: {val_dist}")
        
        # Train the model
        xgb_model.fit(X_fold_train, y_fold_train, 
                    sample_weight=None if len(np.unique(y_fold_train)) == 2 else None)
        
        # Make predictions and calculate accuracy
        fold_preds = xgb_model.predict(X_fold_val)
        fold_accuracy = accuracy_score(y_fold_val, fold_preds)
        cv_scores.append(fold_accuracy)
        
        print(f"Fold {fold + 1} Accuracy: {fold_accuracy:.4f}")
        print(f"Training period: {training_data['date'].iloc[train_idx].min()} to {training_data['date'].iloc[train_idx].max()}")
        print(f"Validation period: {training_data['date'].iloc[val_idx].min()} to {training_data['date'].iloc[val_idx].max()}\n")

    if len(cv_scores) > 0:
        print(f'Time-series cross-validation scores: {cv_scores}')
        print(f'Mean cross-validation score: {np.mean(cv_scores):.4f} (+/- {np.std(cv_scores) * 2:.4f})')
    else:
        print("No valid folds found. Adjusting split size might help.")

    # Train the final model on the full training set
    # Ensure both classes are present in the full training set
    if len(np.unique(y_train)) == 2:
        xgb_model.fit(X_train, y_train)
    else:
        raise ValueError("Training data does not contain both classes (0 and 1)")

    # save the model
    xgb_model.save_model('../models/nfl_moneyline_model.json')

    # Make predictions on the test set
    y_preds = xgb_model.predict(X_test)

    # Calculate accuracy
    xgb_accuracy = accuracy_score(y_test, y_preds)
    print(f'Model Accuracy: {xgb_accuracy}')

    # SHAP analysis
    explainer = shap.TreeExplainer(xgb_model)
    shap_values = explainer.shap_values(X_test)
    shap.summary_plot(shap_values, X_test, plot_type='bar', show=False)

    # Save the plot
    plt.savefig('analysis/shap_summary_plot.png')
    plt.close()

    return xgb_model

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# PREDICTING THE WINNER
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

def predict(xgb_model, testing_data):
    def get_odds(win_prob):
        if win_prob<.5:
            fighterOdds=round(100/win_prob - 100)
            opponentOdds = round(1 / (1 / (1 - win_prob) - 1) * 100)
            return [fighterOdds,-1*opponentOdds]
        else:
            fighterOdds = round(1 / (1 / win_prob - 1) * 100)
            opponentOdds = round(100 / (1 - win_prob) - 100)
            return [-1*fighterOdds,opponentOdds]

    win_count = 0
    counter = 0
    predictions = []
    for index, row in testing_data.iterrows():
        result = row['result']
        clean_row = row.drop([
            'result', 'team', 'opp', 'date', 'week',
            'player_odds', 'opponent_odds',
            'team_spread', 'opp_spread',
            'points', 'opponent_points'
        ])
        clean_row_df = pd.DataFrame([clean_row])
        # convert the row date to YYYY-MM-DD
        row_date = pd.Timestamp(row['date'])
        row_date = row_date.strftime('%Y-%m-%d')

        new_pred = xgb_model.predict_proba(clean_row_df)[0, 1]
        odds = get_odds(new_pred)
        
        pred_result = 'no'    
        if new_pred > 0.5 and result == 1:
            win_count += 1
            pred_result = 'yes'
        elif new_pred < 0.5 and result == 0: # if the prediction is less than 0.5 and the result is 0, then the prediction is correct
            win_count += 1
            pred_result = 'yes'

        predictions.append([row['team'], row['opp'], row['date'], odds[0], odds[1], row['player_odds'], row['opponent_odds'], pred_result])

        counter += 1
        if counter % (len(testing_data) // 4) == 0:
            print(f'{round(counter / len(testing_data) * 100)}% of games predicted: {win_count / counter} accuracy')

    predictions = pd.DataFrame(predictions, columns=['Team', 'Opp', 'Date', 'Odds 1', 'Odds 2', 'Book Odds 1', 'Book Odds 2', 'Result'])

    # print the number of yes predictions
    print(f'Number of yes predictions: {len(predictions[predictions["Result"] == "yes"])}')
    # print the number of no predictions
    print(f'Number of no predictions: {len(predictions[predictions["Result"] == "no"])}')
    print(f'Accuracy: {win_count / len(testing_data)}')

    predictions.to_csv('../data/predictions/moneyline_predictions.csv', index=False)


if __name__ == '__main__':
    # get the use_test_model flag from the command line
    use_test_model = False
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        use_test_model = True

    X_train, X_test, y_train, y_test, training_data, testing_data = load_data()
    model = train(X_train, X_test, y_train, y_test, training_data, use_test_model)
    predict(model, testing_data)