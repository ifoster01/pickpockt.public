import pandas as pd
from functions.general import *
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')

START_AMT = 100
START_OFFSET = 0
COUNTED_MATCHES = 9999

def get_profit(start_amt, max_book_odds, odds_threshold, start_offset, counted_matches):
    # getting the odds predictions from the csv file
    predictions = pd.read_csv('../data/predictions/moneyline_predictions.csv',low_memory=False)

    # slice the predictions to the COUNT_CUTOFF
    predictions = predictions.iloc[start_offset:start_offset+counted_matches]

    profit = start_amt
    refunds = start_amt
    win_count = 0
    lost_count = 0
    total_win = 0
    total = 0
    profits = []
    book_odds_list = []
    upset_win_count = 0
    favorite_win_count = 0

    number_of_bets = 0

    for _, row in predictions.iterrows():
        # getting the result of the match
        result = row['Result']

        total += 1
        if result == 'yes':
            total_win += 1
        
        # getting the predicted odds and the book odds
        predicted_odds = [row['Odds 1'], row['Odds 2']]
        book_odds = [row['Book Odds 1'], row['Book Odds 2']]

        # betting strategy
        if not get_good_event(predicted_odds, book_odds, odds_threshold):
            continue
        
        number_of_bets += 1

        book = book_odds[0] if float(predicted_odds[0]) < odds_threshold else book_odds[1]
        
        if convert_to_probability(book) > max_book_odds:
            continue
        
        bet_size = calculate_bet_size(profit)

        # kelly betting where appropriate
        if predicted_odds[0] < 0 and (book_odds[0] > predicted_odds[0]):
            bet_size = max(kelly_bet(profit, predicted_odds, book_odds)[0], bet_size)
        if predicted_odds[1] < 0 and (book_odds[1] > predicted_odds[1]):
            bet_size = max(kelly_bet(profit, predicted_odds, book_odds)[0], bet_size)
        
        # limiting the bet size to $3,000
        bet_size = min(bet_size, 3000)

        # debugging
        # print(f"{index}: GOOD PICK: ", row['Team'], row['Opp'], result, predicted_odds, book_odds, row['Date'])
        # print("PROFIT PRE BET: ", profit)
        # print("BET SIZE: ", bet_size)
        book_odds_list.append(convert_to_probability(book))

        # updating the profit to reflect specified based on the book odds and the result of the match
        winnings = -1*bet_size
        if result == 'yes' and float(predicted_odds[0]) < odds_threshold:
            if float(book_odds[0]) < 0:
                winnings = -1*(bet_size)*(100/float(book_odds[0]))
                favorite_win_count += 1
            else:
                winnings = (bet_size)*(float(book_odds[0])/100)
                upset_win_count += 1
            profit += winnings
            win_count += 1
        elif result == 'yes' and float(predicted_odds[1]) < odds_threshold:
            if float(book_odds[1]) < 0:
                winnings = -1*(bet_size)*(100/float(book_odds[1]))
                favorite_win_count += 1
            else:
                winnings = (bet_size)*(float(book_odds[1])/100)
                upset_win_count += 1
            profit += winnings
            win_count += 1
        else:
            profit += winnings
            lost_count += 1
        
        # print("Winnings: ", winnings)

        profits.append({
            'profit': profit,
            'date': pd.to_datetime(row['Date'])
        })
        # print("PROFIT POST BET: ", profit)
        # print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")

        # if the profit drops below threshold, refund the bet pool
        if (profit < START_AMT * 0.615):
            refunds += (START_AMT - profit)
            profit = START_AMT

    bet_accuracy = win_count/(win_count+lost_count if win_count+lost_count > 0 else 1)
    full_accuracy = total_win/total

    print(f'~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~')
    # printing the time frame used in the predictions
    # print(f"Time Frame Used: {pd.to_datetime(predictions.iloc[0]['Date']).strftime('%Y-%m-%d')} to {pd.to_datetime(predictions.iloc[-1]['Date']).strftime('%Y-%m-%d')}")

    print(f"Max Book Odds: {max_book_odds}, Odds Threshold: {odds_threshold}")
    print(f"Refunds: {refunds}")
    print(f"BET ACCURACY: {bet_accuracy}, FULL ACCURACY: {full_accuracy}")
    print(f"Total Winnings: ${profit - refunds:,.2f}")
    print(f"Number of Bets: {number_of_bets}")
    print(f'Average book odds: {sum(book_odds_list) / len(book_odds_list) if book_odds_list else 0}')

    # print the percent of wins that were upsets and favorites
    # print(f"Percent of wins that were upsets: {upset_win_count / (upset_win_count + favorite_win_count) * 100}%")
    # print(f"Percent of wins that were favorites: {favorite_win_count / (upset_win_count + favorite_win_count) * 100}%")

    return [profit - refunds, profits]

if __name__ == "__main__":
    # for getting a single profit
    # get_profit(START_AMT, 0.75, -170, START_OFFSET, COUNTED_MATCHES)

    profits = []
    for max_book_odds in [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.9999]:
        for odds_threshold in [-500, -450, -400, -350, -300, -250, -225, -200, -190, -180, -170, -160, -150, -140, -130, -120, -110, -100]:
            profit_info = get_profit(START_AMT, max_book_odds, odds_threshold, START_OFFSET, COUNTED_MATCHES)
            profits.append({
                'max_book_odds': max_book_odds,
                'odds_threshold': odds_threshold,
                'profit': profit_info[0],
                'profits': profit_info[1]
            })

    # get the 5 most profitable combinations
    most_profitable = sorted(profits, key=lambda x: x['profit'], reverse=True)[:5]
    for profit in most_profitable:
        print(f"Max Book Odds: {profit['max_book_odds']}, Odds Threshold: {profit['odds_threshold']}, Profit: ${profit['profit']:,.2f}")
        
        # Extract dates and profit values for plotting
        dates = [entry['date'] for entry in profit['profits']]
        profit_values = [entry['profit'] for entry in profit['profits']]
        
        plt.plot(dates, profit_values, label=f"MBO: {profit['max_book_odds']}, OT: {profit['odds_threshold']}")

    plt.title("Top 5 Most Profitable Strategies")
    plt.xlabel("Date")
    plt.ylabel("Profit")
    plt.xticks(rotation=45)  # Rotate x-axis labels for better readability
    plt.tight_layout()  # Adjust layout to prevent label cutoff
    plt.legend()
    plt.savefig('analysis/profit.png')