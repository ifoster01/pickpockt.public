import math

# getting if the event is one that would be bet on
def get_good_event(predicted_odds, book_odds, odds_threshold):
    if book_odds[0] == 0 or book_odds[1] == 0:
        return False
    if book_odds[0] == -100 and book_odds[1] == 100:
        return False
    if math.isnan(predicted_odds[0]) or math.isnan(predicted_odds[1]):
        return False
    if math.isnan(book_odds[0]) or math.isnan(book_odds[1]):
        return False
    
    # betting strategy
    if not ((float(predicted_odds[0]) < odds_threshold) or (float(predicted_odds[1]) < odds_threshold)):
        return False
    # skipping bets with invalid book odds
    if (abs(float(book_odds[0])) < 100 or abs(float(book_odds[1])) < 100):
        return False
    # skipping bets we don't have the odds for
    if predicted_odds[0] == 0 or predicted_odds[1] == 0:
        return False
    return True

# converting american odds to probabilities
def convert_to_probability(odds):
    if odds < 0:
        return abs(odds) / (abs(odds) + 100)
    else:
        return 100 / (abs(odds) + 100)

# converting probability to american odds
def convert_to_american(probability):
    if probability == 0 or probability == 1:
        return 0

    probability = 100 * probability
    if probability < 50:
        return (100 / (probability / 100)) - 100
    else:
        return (probability / (1 - (probability / 100))) * -1

# calculating the bet amount
def calculate_bet_size(pool):
    # Ensure the pool is at least 1 to avoid log(0)
    if pool < 1:
        return 0.9 * pool

    # Calculate the bet fraction using a logarithmic function
    fraction = max(0, 1 / math.log(pool))
    # print("FRACTION: ", 1 / math.log(pool))
    if fraction > 0.9:
        fraction = 0.9

    # Calculate the bet amount
    bet = fraction * pool
    return bet

def kelly_bet(pool, odds, book):
    if odds[0] == -100 and odds[1] == 100:
        return 0

    if odds[0] > book[0] and odds[1] > book[1]:
        return 0, 0

    odds1_diff = convert_to_probability(odds[0]) - convert_to_probability(book[0])
    odds2_diff = convert_to_probability(odds[1]) - convert_to_probability(book[1])
    if book[0] == 0 or book[1] == 0:
        odds1_diff = 0
        odds2_diff = 0

    # calculating the win probability and the payout proportion for each fighter
    win_prob, payout_1, payout_2 = 0, 0, 0
    if odds1_diff > 0:
        win_prob = convert_to_probability(odds[1])
        if abs(book[0]) == 100:
            payout_1 = 1
        elif book[0] < 0:
            payout_1 = 100/abs(book[0])
        else:
            payout_1 = abs(book[0])/100
    elif odds2_diff > 0:
        win_prob = convert_to_probability(odds[0])
        if abs(book[1]) == 100:
            payout_2 = 1
        elif book[1] < 0:
            payout_2 = 100/abs(book[1])
        else:
            payout_2 = abs(book[1])/100
    else:
        return 0, 0

    # if odds1_diff > 0:
    #     print(f'WIN PROB 1: {(1 - win_prob)} from {odds[0]} and {book[0]}')
    #     print(f'WIN PROB 2: {win_prob} from {odds[1]} and {book[1]}')
    # else:
    #     print(f'WIN PROB 1: {win_prob} from {odds[0]} and {book[0]}')
    #     print(f'WIN PROB 2: {(1 - win_prob)} from {odds[1]} and {book[1]}')
    # print("PAYOUT 1: ", payout_1)
    # print("PAYOUT 2: ", payout_2)

    # calculating the bet size according to the Kelly Criterion
    bet = 0
    if odds1_diff > 0: # if we are betting on the first fighter
        bet = (1 - win_prob) - (win_prob / payout_1)
    else: # if the odds are positive, the second fighter is the favorite
        bet = (1 - win_prob) - (win_prob / payout_2)

    # bet = min(0.4, bet)

    # print("BET: ", bet)
    
    return abs(bet*pool), 1 if odds1_diff > 0 else 2