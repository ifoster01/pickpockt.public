def get_team_from_name(team):
    team_names = {
        'crd': ['Arizona Cardinals', 'Cardinals', 'ARI Cardinals'],
        'atl': ['Atlanta Falcons', 'Falcons', 'ATL Falcons'],
        'rav': ['Baltimore Ravens', 'Ravens', 'BAL Ravens'],
        'buf': ['Buffalo Bills', 'Bills', 'BUF Bills'],
        'car': ['Carolina Panthers', 'Panthers', 'CAR Panthers'],
        'chi': ['Chicago Bears', 'Bears', 'CHI Bears'],
        'cin': ['Cincinnati Bengals', 'Bengals', 'CIN Bengals'],
        'cle': ['Cleveland Browns', 'Browns', 'CLE Browns'],
        'dal': ['Dallas Cowboys', 'Cowboys', 'DAL Cowboys'],
        'den': ['Denver Broncos', 'Broncos', 'DEN Broncos'],
        'det': ['Detroit Lions', 'Lions', 'DET Lions'],
        'gnb': ['Green Bay Packers', 'Packers', 'GB Packers'],
        'htx': ['Houston Texans', 'Texans', 'HOU Texans'],
        'clt': ['Indianapolis Colts', 'Colts', 'IND Colts'],
        'jax': ['Jacksonville Jaguars', 'Jaguars', 'JAX Jaguars'],
        'kan': ['Kansas City Chiefs', 'Chiefs', 'KC Chiefs'],
        'rai': ['Las Vegas Raiders', 'Oakland Raiders', 'Raiders', 'LV Raiders'],
        'sdg': ['Los Angeles Chargers', 'San Diego Chargers', 'Chargers', 'LA Chargers'],
        'ram': ['Los Angeles Rams', 'St. Louis Rams', 'Rams', 'LA Rams'],
        'mia': ['Miami Dolphins', 'Dolphins', 'MIA Dolphins'],
        'min': ['Minnesota Vikings', 'Vikings', 'MIN Vikings'],
        'nwe': ['New England Patriots', 'Patriots', 'NE Patriots'],
        'nor': ['New Orleans Saints', 'Saints', 'NO Saints'],
        'nyg': ['New York Giants', 'Giants', 'NY Giants'],
        'nyj': ['New York Jets', 'Jets', 'NY Jets'],
        'phi': ['Philadelphia Eagles', 'Eagles', 'PHI Eagles'],
        'pit': ['Pittsburgh Steelers', 'Steelers', 'PIT Steelers'],
        'sea': ['Seattle Seahawks', 'Seahawks', 'SEA Seahawks'],
        'sfo': ['San Francisco 49ers', '49ers', 'SF 49ers'],
        'tam': ['Tampa Bay Buccaneers', 'Buccaneers', 'TB Buccaneers'],
        'oti': ['Tennessee Titans', 'Tennessee Oilers', 'Houston Oilers', 'Titans', 'Oilers', 'TEN Titans'],
        'was': ['Washington Commanders', 'Washington Football Team', 'Washington Redskins', 'Commanders', 'Redskins', 'WAS Commanders']
    }

    for key, value in team_names.items():
        if team in value:
            return key

def get_full_name_from_team(team):
    team_names = {
        'crd': ['ARI Cardinals'],
        'atl': ['ATL Falcons'],
        'rav': ['BAL Ravens'],
        'buf': ['BUF Bills'],
        'car': ['CAR Panthers'],
        'chi': ['CHI Bears'],
        'cin': ['CIN Bengals'],
        'cle': ['CLE Browns'],
        'dal': ['DAL Cowboys'],
        'den': ['DEN Broncos'],
        'det': ['DET Lions'],
        'gnb': ['GB Packers'],
        'htx': ['HOU Texans'],
        'clt': ['IND Colts'],
        'jax': ['JAX Jaguars'],
        'kan': ['KC Chiefs'],
        'rai': ['LV Raiders'],
        'sdg': ['LA Chargers'],
        'ram': ['LA Rams'],
        'mia': ['MIA Dolphins'],
        'min': ['MIN Vikings'],
        'nwe': ['NE Patriots'],
        'nor': ['NO Saints'],
        'nyg': ['NY Giants'],
        'nyj': ['NY Jets'],
        'phi': ['PHI Eagles'],
        'pit': ['PIT Steelers'],
        'sea': ['SEA Seahawks'],
        'sfo': ['SF 49ers'],
        'tam': ['TB Buccaneers'],
        'oti': ['TEN Titans'],
        'was': ['WAS Commanders']
    }

    return team_names[team][0]

def get_name_from_team(team):
    team_names = {
        'crd': ['Arizona Cardinals', 'Cardinals'],
        'atl': ['Atlanta Falcons', 'Falcons'],
        'rav': ['Baltimore Ravens', 'Ravens'],
        'buf': ['Buffalo Bills', 'Bills'],
        'car': ['Carolina Panthers', 'Panthers'],
        'chi': ['Chicago Bears', 'Bears'],
        'cin': ['Cincinnati Bengals', 'Bengals'],
        'cle': ['Cleveland Browns', 'Browns'],
        'dal': ['Dallas Cowboys', 'Cowboys'],
        'den': ['Denver Broncos', 'Broncos'],
        'det': ['Detroit Lions', 'Lions'],
        'gnb': ['Green Bay Packers', 'Packers'],
        'htx': ['Houston Texans', 'Texans'],
        'clt': ['Indianapolis Colts', 'Colts'],
        'jax': ['Jacksonville Jaguars', 'Jaguars'],
        'kan': ['Kansas City Chiefs', 'Chiefs'],
        'rai': ['Las Vegas Raiders', 'Oakland Raiders', 'Raiders'],
        'sdg': ['Los Angeles Chargers', 'San Diego Chargers', 'Chargers'],
        'ram': ['Los Angeles Rams', 'St. Louis Rams', 'Rams'],
        'mia': ['Miami Dolphins', 'Dolphins'],
        'min': ['Minnesota Vikings', 'Vikings'],
        'nwe': ['New England Patriots', 'Patriots'],
        'nor': ['New Orleans Saints', 'Saints'],
        'nyg': ['New York Giants', 'Giants'],
        'nyj': ['New York Jets', 'Jets'],
        'phi': ['Philadelphia Eagles', 'Eagles'],
        'pit': ['Pittsburgh Steelers', 'Steelers'],
        'sea': ['Seattle Seahawks', 'Seahawks'],
        'sfo': ['San Francisco 49ers', '49ers'],
        'tam': ['Tampa Bay Buccaneers', 'Buccaneers'],
        'oti': ['Tennessee Titans', 'Tennessee Oilers', 'Houston Oilers', 'Titans'],
        'was': ['Washington Commanders', 'Washington Football Team', 'Washington Redskins', 'Commanders']
    }

    return team_names[team][0]

def convert_odds_to_american(odds):
    try:
        odds = float(odds)
        if odds < 2.0:
            return round(-100 / (odds - 1))
        else:
            return round((odds - 1) * 100)
    except (ValueError, ZeroDivisionError):
        print(f"Error converting odds: {odds}")
        return None