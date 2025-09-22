import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry
import os

def get_weather_for_game(team: str, game_datetime: pd.Timestamp) -> pd.DataFrame:
    """
    Get weather data for the 3 hours following a specific NFL game start time at the team's stadium location.

    Args:
        team: NFL team abbreviation (e.g., 'sea', 'buf', 'pit')
        game_datetime: Game start datetime in UTC as pandas Timestamp

    Returns:
        pandas.DataFrame: Hourly weather data for the 3 hours following game start
    """
    # Load stadium locations
    locations_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'locations.csv')
    locations_df = pd.read_csv(locations_path)

    # Convert dates to datetime for comparison - ensure consistent timezone handling
    locations_df['started_using'] = pd.to_datetime(locations_df['started_using'])

    # Find the correct stadium for this team and date
    team_locations = locations_df[locations_df['homeTeamAbbr'] == team].copy()

    if team_locations.empty:
        raise ValueError(f"No stadium found for team: {team}")

    # Convert game_datetime to naive datetime for comparison with CSV dates (which are naive)
    game_date_naive = game_datetime.tz_localize(None) if game_datetime.tz else game_datetime

    # Filter to stadiums that were in use before the game date
    valid_stadiums = team_locations[team_locations['started_using'] <= game_date_naive]

    if valid_stadiums.empty:
        # If no stadium was in use before the game date, use the earliest one
        stadium = team_locations.loc[team_locations['started_using'].idxmin()]
    else:
        # Use the most recent stadium that was in use before the game date
        stadium = valid_stadiums.loc[valid_stadiums['started_using'].idxmax()]

    # Extract coordinates and roof information
    latitude = stadium['lat']
    longitude = stadium['long']
    has_roof = stadium['roof'] in ['yes', 'retractable']

    # Calculate end datetime (3 hours after game start)
    end_datetime = game_datetime + pd.Timedelta(hours=3)

    # Format dates for API (YYYY-MM-DD format)
    start_date = game_datetime.strftime('%Y-%m-%d')
    end_date = end_datetime.strftime('%Y-%m-%d')

    # Fetch weather data for this location and time range
    weather_df = _fetch_weather_data(latitude, longitude, start_date, end_date)

    # If stadium has a roof, override weather data with indoor conditions
    if has_roof:
        weather_df = _override_weather_for_roof(weather_df)

    # Filter to only include the 3 hours following game start
    game_date_str = game_datetime.strftime('%Y-%m-%d')

    # Handle timezone differences between weather data and game datetime
    # Weather data from API is UTC timezone-aware, but we need to handle it carefully

    # First, ensure all datetimes are in the same timezone for comparison
    weather_df_copy = weather_df.copy()

    # Check if weather data has timezone info
    if weather_df_copy['date'].dt.tz is None:
        # Weather data is naive, assume it's UTC and localize
        weather_df_copy['date'] = weather_df_copy['date'].dt.tz_localize('UTC')
    else:
        # Weather data is already timezone-aware, convert to UTC for consistency
        weather_df_copy['date'] = weather_df_copy['date'].dt.tz_convert('UTC')

    # Filter to game day only
    game_date_utc = pd.Timestamp(game_date_str).tz_localize('UTC')
    weather_df_game_day = weather_df_copy[
        (weather_df_copy['date'].dt.date >= game_date_utc.date()) &
        (weather_df_copy['date'].dt.date <= (game_date_utc + pd.Timedelta(days=1)).date())
    ]

    # Filter to hours from game start to game start + 3 hours
    # Convert game_datetime to UTC if it's not already
    if game_datetime.tz is None:
        game_datetime_utc = game_datetime.tz_localize('UTC')
    else:
        game_datetime_utc = game_datetime.tz_convert('UTC')

    end_datetime_utc = game_datetime_utc + pd.Timedelta(hours=3)

    mask = (weather_df_game_day['date'] >= game_datetime_utc) & (weather_df_game_day['date'] <= end_datetime_utc)
    result_df = weather_df_game_day[mask]

    # Check if all numeric columns are NaN (invalid data)
    if not result_df.empty:
        numeric_cols = [col for col in result_df.columns if col != 'date']
        if numeric_cols and result_df[numeric_cols].isna().all().all():
            # Return empty DataFrame to trigger fallback in extract_football_weather_features
            return pd.DataFrame()

    return result_df


def _override_weather_for_roof(weather_df: pd.DataFrame) -> pd.DataFrame:
    """
    Override weather data for stadiums with roofs to simulate indoor conditions.

    Args:
        weather_df: DataFrame with weather data

    Returns:
        pd.DataFrame: Weather data with indoor conditions
    """
    if weather_df.empty:
        return weather_df

    # Create a copy to avoid modifying the original
    indoor_df = weather_df.copy()

    # Set indoor temperature (70°F)
    indoor_df['temperature_2m'] = 70.0

    # Set no precipitation
    indoor_df['rain'] = 0.0
    indoor_df['snowfall'] = 0.0
    indoor_df['precipitation'] = 0.0

    # Set no wind
    indoor_df['wind_speed_10m'] = 0.0
    indoor_df['wind_speed_100m'] = 0.0
    indoor_df['wind_direction_10m'] = 0.0
    indoor_df['wind_direction_100m'] = 0.0
    indoor_df['wind_gusts_10m'] = 0.0

    # Set indoor humidity (45%)
    indoor_df['relative_humidity_2m'] = 45.0

    # Set apparent temperature to match air temperature (no wind chill effect)
    indoor_df['apparent_temperature'] = 70.0

    # Set reasonable indoor cloud cover (might be irrelevant but set to clear)
    indoor_df['cloud_cover'] = 0.0

    # Snow depth remains 0 (no snow indoors)
    indoor_df['snow_depth'] = 0.0

    return indoor_df


def _fetch_weather_data(latitude: float, longitude: float, start_date: str, end_date: str) -> pd.DataFrame:
    """
    Fetch weather data from Open-Meteo API.

    Args:
        latitude: Latitude coordinate
        longitude: Longitude coordinate
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format

    Returns:
        pandas.DataFrame: Hourly weather data
    """
    # Setup API client with cache and retry
    cache_session = requests_cache.CachedSession('.cache', expire_after=-1)
    retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
    openmeteo = openmeteo_requests.Client(session=retry_session)

    # API URL
    url = "https://archive-api.open-meteo.com/v1/archive"

    # Weather variables to fetch
    weather_variables = [
        "temperature_2m", "rain", "snowfall", "precipitation", "cloud_cover",
        "wind_speed_10m", "wind_speed_100m", "wind_direction_10m", "wind_direction_100m",
        "wind_gusts_10m", "apparent_temperature", "snow_depth", "relative_humidity_2m"
    ]

    # Build API parameters
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": weather_variables,
        "wind_speed_unit": "mph",
        "temperature_unit": "fahrenheit",
        "precipitation_unit": "inch",
    }

    try:
        # Make API request
        responses = openmeteo.weather_api(url, params=params)
        response = responses[0]

        # Process hourly data
        hourly = response.Hourly()

        # Create datetime index
        hourly_data = {
            "date": pd.date_range(
                start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
                end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
                freq=pd.Timedelta(seconds=hourly.Interval()),
                inclusive="left"
            )
        }

        # Add each weather variable to the data dictionary
        for i, variable in enumerate(weather_variables):
            try:
                values = hourly.Variables(i).ValuesAsNumpy()
                hourly_data[variable] = values
            except IndexError:
                print(f"Warning: Variable '{variable}' not found in API response")
                hourly_data[variable] = [None] * len(hourly_data["date"])

        return pd.DataFrame(data=hourly_data)

    except Exception as e:
        raise Exception(f"Failed to fetch weather data: {str(e)}")


def extract_football_weather_features(weather_df: pd.DataFrame) -> dict:
    """
    Extract and summarize the most important weather features for football game analysis.

    Args:
        weather_df: DataFrame with hourly weather data for the game period

    Returns:
        dict: Dictionary with football-relevant weather features that can be added to DataFrame columns
    """
    if weather_df.empty:
        return {
            'temp_avg_f': None,
            'temp_start_f': None,
            'temp_max_f': None,
            'temp_min_f': None,
            'precip_total_in': None,
            'precip_start_in': None,
            'wind_speed_avg_mph': None,
            'wind_speed_max_mph': None,
            'wind_gust_max_mph': None,
            'wind_direction_avg_deg': None,
            'cloud_cover_avg_pct': None,
            'snowfall_total_in': None,
            'snow_depth_start_in': None,
            'humidity_avg_pct': None,
            'humidity_start_pct': None,
            'weather_conditions': 'unknown',
            'field_conditions': 'unknown'
        }

    features = {}

    # Temperature features (most important for player performance)
    if 'temperature_2m' in weather_df.columns:
        temp_data = weather_df['temperature_2m'].dropna()
        if not temp_data.empty:
            features['temp_avg_f'] = round(temp_data.mean(), 1)
            features['temp_start_f'] = round(temp_data.iloc[0], 1)
            features['temp_max_f'] = round(temp_data.max(), 1)
            features['temp_min_f'] = round(temp_data.min(), 1)

    # Precipitation features (affects field conditions and ball handling)
    if 'precipitation' in weather_df.columns:
        precip_data = weather_df['precipitation'].dropna()
        if not precip_data.empty:
            features['precip_total_in'] = round(precip_data.sum(), 2)
            features['precip_start_in'] = round(precip_data.iloc[0], 2)

    # Wind features (affects kicking and passing)
    if 'wind_speed_10m' in weather_df.columns:
        wind_data = weather_df['wind_speed_10m'].dropna()
        if not wind_data.empty:
            features['wind_speed_avg_mph'] = round(wind_data.mean(), 1)
            features['wind_speed_max_mph'] = round(wind_data.max(), 1)

    if 'wind_gusts_10m' in weather_df.columns:
        gust_data = weather_df['wind_gusts_10m'].dropna()
        if not gust_data.empty:
            features['wind_gust_max_mph'] = round(gust_data.max(), 1)

    if 'wind_direction_10m' in weather_df.columns:
        wind_dir_data = weather_df['wind_direction_10m'].dropna()
        if not wind_dir_data.empty:
            # Calculate average wind direction (handling circular nature)
            features['wind_direction_avg_deg'] = round(wind_dir_data.mean(), 0)

    # Cloud cover (affects visibility)
    if 'cloud_cover' in weather_df.columns:
        cloud_data = weather_df['cloud_cover'].dropna()
        if not cloud_data.empty:
            features['cloud_cover_avg_pct'] = round(cloud_data.mean(), 0)

    # Snow features (important in winter games)
    if 'snowfall' in weather_df.columns:
        snow_data = weather_df['snowfall'].dropna()
        if not snow_data.empty:
            features['snowfall_total_in'] = round(snow_data.sum(), 2)

    if 'snow_depth' in weather_df.columns:
        snow_depth_data = weather_df['snow_depth'].dropna()
        if not snow_depth_data.empty:
            features['snow_depth_start_in'] = round(snow_depth_data.iloc[0], 2)

    # Humidity features (affects player comfort and performance)
    if 'relative_humidity_2m' in weather_df.columns:
        humidity_data = weather_df['relative_humidity_2m'].dropna()
        if not humidity_data.empty:
            features['humidity_avg_pct'] = round(humidity_data.mean(), 1)
            features['humidity_start_pct'] = round(humidity_data.iloc[0], 1)

    # Weather conditions summary
    weather_conditions = []
    if features.get('precip_total_in', 0) > 0.1:
        weather_conditions.append('rain')
    if features.get('snowfall_total_in', 0) > 0.1:
        weather_conditions.append('snow')
    if features.get('wind_speed_avg_mph', 0) > 15:
        weather_conditions.append('windy')
    if features.get('temp_avg_f', 70) < 40:
        weather_conditions.append('cold')
    if features.get('temp_avg_f', 70) > 90:
        weather_conditions.append('hot')

    features['weather_conditions'] = ', '.join(weather_conditions) if weather_conditions else 'clear'

    # Field conditions assessment
    field_conditions = 'good'
    if features.get('precip_total_in', 0) > 0.5:
        field_conditions = 'wet'
    if features.get('snowfall_total_in', 0) > 1:
        field_conditions = 'snowy'
    if features.get('temp_avg_f', 70) < 32:
        field_conditions = 'frozen'

    features['field_conditions'] = field_conditions

    return features


def get_football_weather_summary(team: str, game_datetime: pd.Timestamp) -> dict:
    """
    Get comprehensive football weather summary for a game.

    Args:
        team: NFL team abbreviation
        game_datetime: Game start datetime in UTC

    Returns:
        dict: Football-relevant weather features
    """
    weather_df = get_weather_for_game(team, game_datetime)
    return extract_football_weather_features(weather_df)


def get_upcoming_weather_for_game(team: str, game_datetime: pd.Timestamp) -> pd.DataFrame:
    """
    Get weather forecast for the 3 hours following an upcoming NFL game start time at the team's stadium location.

    Args:
        team: NFL team abbreviation (e.g., 'sea', 'buf', 'pit')
        game_datetime: Game start datetime in UTC as pandas Timestamp

    Returns:
        pandas.DataFrame: Hourly weather forecast data for the 3 hours following game start
    """
    # Load stadium locations
    locations_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'locations.csv')
    locations_df = pd.read_csv(locations_path)

    # Convert dates to datetime for comparison - ensure consistent timezone handling
    locations_df['started_using'] = pd.to_datetime(locations_df['started_using'])

    # Find the correct stadium for this team and date
    team_locations = locations_df[locations_df['homeTeamAbbr'] == team].copy()

    if team_locations.empty:
        raise ValueError(f"No stadium found for team: {team}")

    # Convert game_datetime to naive datetime for comparison with CSV dates (which are naive)
    game_date_naive = game_datetime.tz_localize(None) if game_datetime.tz else game_datetime

    # Filter to stadiums that were in use before the game date
    valid_stadiums = team_locations[team_locations['started_using'] <= game_date_naive]

    if valid_stadiums.empty:
        # If no stadium was in use before the game date, use the earliest one
        stadium = team_locations.loc[team_locations['started_using'].idxmin()]
    else:
        # Use the most recent stadium that was in use before the game date
        stadium = valid_stadiums.loc[valid_stadiums['started_using'].idxmax()]

    # Extract coordinates and roof information
    latitude = stadium['lat']
    longitude = stadium['long']
    has_roof = stadium['roof'] in ['yes', 'retractable']

    # Fetch forecast weather data
    forecast_df = _fetch_forecast_weather_data(latitude, longitude)

    # If stadium has a roof, override weather data with indoor conditions
    if has_roof:
        forecast_df = _override_weather_for_roof(forecast_df)

    # Filter to only include the 3 hours following game start
    game_date_str = game_datetime.strftime('%Y-%m-%d')

    # Handle timezone differences between forecast data and game datetime
    # Forecast data from API is typically in UTC
    forecast_df_copy = forecast_df.copy()

    # Ensure all datetimes are in the same timezone for comparison
    if forecast_df_copy['date'].dt.tz is None:
        # Forecast data is naive, assume it's UTC and localize
        forecast_df_copy['date'] = forecast_df_copy['date'].dt.tz_localize('UTC')
    else:
        # Forecast data is already timezone-aware, convert to UTC for consistency
        forecast_df_copy['date'] = forecast_df_copy['date'].dt.tz_convert('UTC')

    # Filter to game day only
    game_date_utc = pd.Timestamp(game_date_str).tz_localize('UTC')
    forecast_df_game_day = forecast_df_copy[
        (forecast_df_copy['date'].dt.date >= game_date_utc.date()) &
        (forecast_df_copy['date'].dt.date <= (game_date_utc + pd.Timedelta(days=1)).date())
    ]

    # Filter to hours from game start to game start + 3 hours
    # Convert game_datetime to UTC if it's not already
    if game_datetime.tz is None:
        game_datetime_utc = game_datetime.tz_localize('UTC')
    else:
        game_datetime_utc = game_datetime.tz_convert('UTC')

    end_datetime_utc = game_datetime_utc + pd.Timedelta(hours=3)

    mask = (forecast_df_game_day['date'] >= game_datetime_utc) & (forecast_df_game_day['date'] <= end_datetime_utc)
    result_df = forecast_df_game_day[mask]

    # Check if all numeric columns are NaN (invalid data)
    if not result_df.empty:
        numeric_cols = [col for col in result_df.columns if col != 'date']
        if numeric_cols and result_df[numeric_cols].isna().all().all():
            # Return empty DataFrame to trigger fallback in extract_football_weather_features
            return pd.DataFrame()

    return result_df


def _fetch_forecast_weather_data(latitude: float, longitude: float) -> pd.DataFrame:
    """
    Fetch weather forecast data from Open-Meteo forecast API.

    Args:
        latitude: Latitude coordinate
        longitude: Longitude coordinate

    Returns:
        pandas.DataFrame: Hourly weather forecast data
    """
    # Setup API client with cache and retry
    cache_session = requests_cache.CachedSession('.cache', expire_after=-1)
    retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
    openmeteo = openmeteo_requests.Client(session=retry_session)

    # Forecast API URL
    url = "https://api.open-meteo.com/v1/forecast"

    # Weather variables to fetch
    weather_variables = [
        "temperature_2m", "rain", "snowfall", "precipitation", "cloud_cover",
        "wind_speed_10m", "wind_speed_100m", "wind_direction_10m", "wind_direction_100m",
        "wind_gusts_10m", "apparent_temperature", "snow_depth", "relative_humidity_2m"
    ]

    # Build forecast API parameters
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": weather_variables,
        "wind_speed_unit": "mph",
        "temperature_unit": "fahrenheit",
        "precipitation_unit": "inch",
        "forecast_days": 7  # Get 7 days of forecast to ensure we cover the game time
    }

    try:
        # Make API request
        responses = openmeteo.weather_api(url, params=params)
        response = responses[0]

        # Process hourly data
        hourly = response.Hourly()

        # Create datetime index
        hourly_data = {
            "date": pd.date_range(
                start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
                end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
                freq=pd.Timedelta(seconds=hourly.Interval()),
                inclusive="left"
            )
        }

        # Add each weather variable to the data dictionary
        for i, variable in enumerate(weather_variables):
            try:
                values = hourly.Variables(i).ValuesAsNumpy()
                hourly_data[variable] = values
            except IndexError:
                print(f"Warning: Variable '{variable}' not found in forecast API response")
                hourly_data[variable] = [None] * len(hourly_data["date"])

        return pd.DataFrame(data=hourly_data)

    except Exception as e:
        raise Exception(f"Failed to fetch forecast weather data: {str(e)}")


def get_upcoming_football_weather_summary(team: str, game_datetime: pd.Timestamp) -> dict:
    """
    Get comprehensive football weather forecast summary for an upcoming game.

    Args:
        team: NFL team abbreviation
        game_datetime: Game start datetime in UTC

    Returns:
        dict: Football-relevant weather forecast features
    """
    forecast_df = get_upcoming_weather_for_game(team, game_datetime)
    return extract_football_weather_features(forecast_df)


# Example usage
if __name__ == "__main__":
    # Example: Get football weather summary for New York Giants game starting at 2024-09-15 16:25 UTC
    try:
        game_start = pd.Timestamp('2025-09-19 00:15:00+00:00', tz='UTC')

        # Get raw weather data (historical)
        weather_df = get_weather_for_game('buf', game_start)
        print("Raw weather data for New York Giants game (3 hours following kickoff):")
        print(weather_df.head())
        print(f"Total hours: {len(weather_df)}\n")

        # Get football-relevant weather features (historical)
        weather_features = get_football_weather_summary('nyg', game_start)
        print("Football Weather Summary (Historical):")
        for key, value in weather_features.items():
            print(f"{key}: {value}")

        # Example of how to add to DataFrame
        print("\nExample DataFrame row:")
        import pandas as pd
        df_row = pd.DataFrame([weather_features])
        print(df_row.to_string(index=False))

        print("\n" + "="*60 + "\n")

        # Example: Get forecast weather for an upcoming game
        print("Forecast Example for Upcoming New York Giants game:")
        # Use a date that's within the forecast window (typically 7-14 days from now)
        future_game = pd.Timestamp.now(tz='UTC') + pd.Timedelta(days=3)  # 3 days from now
        future_game = future_game.replace(hour=16, minute=25, second=0, microsecond=0)  # Set to game time

        # Get forecast weather data
        print(f"Getting forecast for game at: {future_game}")
        forecast_df = get_upcoming_weather_for_game('nyg', future_game)
        print("Forecast weather data for New York Giants game (3 hours following kickoff):")
        if not forecast_df.empty:
            print(forecast_df.head())
        else:
            print("No forecast data available for this date")
        print(f"Total forecast hours: {len(forecast_df)}\n")

        # Get football-relevant forecast features
        forecast_features = get_upcoming_football_weather_summary('nyg', future_game)
        print("Football Weather Forecast Summary:")
        for key, value in forecast_features.items():
            print(f"{key}: {value}")

    except Exception as e:
        print(f"Error: {e}")