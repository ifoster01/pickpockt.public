import sys
import pandas as pd
from functions.fetch_weather_data import *
from time import sleep


class WeatherProcessor:
  def __init__(self, processed_data):
    print('initializing weather processor...')
    self.processed_data = processed_data.copy()
    self.processed_data['date'] = pd.to_datetime(self.processed_data['date'])
  
  def add_historical_weather_data(self):
    print(f'adding historical weather data to {len(self.processed_data)} rows')
    # Make a copy to avoid SettingWithCopyWarning when working with DataFrame slices
    data = self.processed_data.copy()

    # read in the game weather data
    game_weather_data = pd.read_csv('../data/raw/game_weather_data.csv')
    # Convert the 'date' column to datetime and extract the date string for all rows
    game_weather_data = game_weather_data.copy()
    game_weather_data['date'] = game_weather_data['date'].apply(lambda d: pd.to_datetime(d).strftime('%Y-%m-%d'))

    # add the weather data to the data
    for index, row in data.iterrows():
      try:
        game_date = pd.to_datetime(row['date']).strftime('%Y-%m-%d')

        # get the home team
        game_weather_data_row = game_weather_data[
            (
                ((game_weather_data['team'] == row['team']) & (game_weather_data['opp'] == row['opp'])) |
                ((game_weather_data['team'] == row['opp']) & (game_weather_data['opp'] == row['team']))
            ) & (game_weather_data['date'] == game_date)
        ]

        if len(game_weather_data_row) == 0:
          print(f"No weather data found for {row['team']} vs {row['opp']} on {row['date']}")
          continue

        data.loc[index, 'temp_avg_f'] = game_weather_data_row['temp_avg_f'].values[0]
        data.loc[index, 'precip_total_in'] = game_weather_data_row['precip_total_in'].values[0]
        data.loc[index, 'wind_speed_avg_mph'] = game_weather_data_row['wind_speed_avg_mph'].values[0]
        data.loc[index, 'wind_gust_max_mph'] = game_weather_data_row['wind_gust_max_mph'].values[0]
        data.loc[index, 'wind_direction_avg_deg'] = game_weather_data_row['wind_direction_avg_deg'].values[0]
        data.loc[index, 'snowfall_total_in'] = game_weather_data_row['snowfall_total_in'].values[0]
        data.loc[index, 'humidity_avg_pct'] = game_weather_data_row['humidity_avg_pct'].values[0]
      except Exception as e:
        print(f"Error adding weather data to row {index} {row['team']} vs {row['opp']} on {row['date']}: {e}")
        continue

    return data

if __name__ == '__main__':
  # read in the processed data
  processed_data = pd.read_csv('../data/processed/moneyline_processed_data.csv')

  # add the weather data to the processed data
  weather_processor = WeatherProcessor(processed_data)
  weather_data = weather_processor.add_historical_weather_data()

  # write the weather data to a csv file
  weather_data.to_csv('../data/processed/moneyline_processed_data.csv', index=False)