### Utilidades

import pandas as pd

# Fechas de inicios de temporada

inicios = ['2024-07-05', '2025-01-10', '2025-07-11']
inicios = pd.to_datetime(inicios, format = '%Y-%m-%d')
inicios = inicios.map(lambda x : x.strftime('%d/%m/%Y'))
inicios = pd.to_datetime(inicios, format = '%d/%m/%Y')

# Calcular la temporada, manual

def set_season(x):

  if str(x)>='2024-07-05' and str(x) <= '2024-11-12':

    return '2402'

  elif str(x)>='2025-01-10' and str(x) <= '2025-05-26':

    return '2501'

  elif str(x) >= '2025-07-11':

    return '2502'

  else:

    return np.nan

# Resultado en función de la delta de goles

def set_outcome(x):

  if x > 0:

    return 'win'

  elif x < 0:

    return 'loss'

  else:

    return 'draw'

# Determinar el número de ocurrencias de un dato en una base

def check_count(x, df):

  if x in df.value_counts():

    return df.value_counts().loc[x]

  else:

    return 0.0

# Extraer rachas de una lista 0-1

def extract_streak(u):

  a = 0
  streak = 0

  if len(u) == 1 and u[0] == 0:

    return 0

  elif len(u) == 1 and u[0] == 1:

    return 1

  elif u[-1] == 0:

    return 0

  else:

    j = 1

    while j <= len(u) and u[-j] != 0:

      a += 1
      j += 1

  return a

## Funciones de limpieza

# Homogeneizar columnas y teams

def set_clean_cols(data):

  data.home_team_name = data.home_team_name.replace(['JuÃ¡rez', 'AtlÃ©tico San Luis', 'LeÃ³n', 'QuerÃ©taro', 'AmÃ©rica', 'MazatlÃ¡n'], ['Juarez', 'San Luis', 'Leon', 'Queretaro', 'America', 'Mazatlan'])
  data.away_team_name = data.away_team_name.replace(['JuÃ¡rez', 'AtlÃ©tico San Luis', 'LeÃ³n', 'QuerÃ©taro', 'AmÃ©rica', 'MazatlÃ¡n'], ['Juarez', 'San Luis', 'Leon', 'Queretaro', 'America', 'Mazatlan'])

  data = data.rename(columns = {'Game Week' : 'GameWeek', 'Pre-Match PPG (Home)' : 'pm_ppg_home', 'Pre-Match PPG (Away)' : 'pm_ppg_away', 'Home Team Pre-Match xG' : 'home_team_pm_xg', 'Away Team Pre-Match xG' : 'away_team_pm_xg'})
  data = data.rename(columns = {'home_team_name' : 'HT', 'away_team_name': 'AT', 'home_team_goal_count' : 'GoalsScoredHT', 'away_team_goal_count' : 'GoalsScoredAT'})

  return data

descriptores = ['date_GMT', 'HT', 'AT', 'GameWeek', 'GoalsScoredHT', 'GoalsScoredAT']

def set_descriptors(data):

  # data = data[data.status == 'complete']

  data = data[descriptores]

  return data

def clean_data(data):

  data = set_clean_cols(data)
  data = set_descriptors(data)

  return data

## Funciones para inputar entradas vacías

def set_dates(data):

  data.date_GMT = pd.to_datetime(data.date_GMT, format = '%b %d %Y - %I:%M%p')
  data.date_GMT = data.date_GMT.map(lambda x : x.strftime('%d/%m/%Y'))
  data.date_GMT = pd.to_datetime(data.date_GMT, format = '%d/%m/%Y')

  return data

def set_season_col(data):

  data['Season'] = data.date_GMT.map(set_season)

  return data

def set_calendar(data):

  seasons = extract_season(data)

  temps = []

  for k in range(len(seasons)):

    season = seasons[k]
    inicio = inicios[k]

    datatemp = data[data.Season == season]
    datatemp['CalendarWeek'] = datatemp.date_GMT.map(lambda x : int((x-inicio).total_seconds()//(60*60*24*7)+1))

    temps += [datatemp]

  data = pd.concat(temps, axis = 0)

  return data

def rebuild_calendar(data, seasons):

  for season in seasons:

    datatemp = data[data.Season == season]

    temp_weeks = list(datatemp.CalendarWeek.unique())

    weekmax = max(temp_weeks)
    weekmin = min(temp_weeks)

    week_recon = list(range(weekmin, weekmax+1))[0:len(temp_weeks)]

    for j in range(0,len(temp_weeks)):

      datatemp_week = datatemp[datatemp.CalendarWeek == temp_weeks[j]]

      for k in datatemp_week.index:

        data.loc[k, 'CalendarWeek'] = week_recon[j]

    return data

def input_gameweek(data):

  a = 0

  seasons = extract_season(data)

  while data.GameWeek.isna().sum()>0:

    a += 1

    if a < 5:

      data['Weekday'] = data.date_GMT.dt.weekday

      for season in seasons:

        datatemp = data[(data.Season == season) & (data.GameWeek.isna())]

        for j in datatemp.index:

          if j > 0 and j < datatemp.shape[0] and data.loc[j-1, 'GameWeek'] == data.loc[j+1, 'GameWeek']:

            data.loc[j, 'GameWeek'] = data.loc[j-1,'GameWeek']

          elif data.loc[j, 'Weekday'] <= 5 and data.loc[j, 'Weekday'] >= 2:

            datatemp_week = data[data.index > j].GameWeek
            data.loc[j, 'GameWeek'] = datatemp_week.iloc[0]

          else:

            datatemp_week = data[data.index < j].GameWeek
            data.loc[j, 'GameWeek'] = datatemp_week.iloc[-1]

      if a >= 5:

        print('Demasiados NAs')

        break

  data.GameWeek = data.GameWeek.astype('int')

  return data

def input_data(data):

  data = set_dates(data)

  data = set_season_col(data)

  seasons = extract_season(data)

  data = set_calendar(data)

  data = rebuild_calendar(data, seasons)

  data = input_gameweek(data)

  return seasons, data

## Funciones de diseño de características

def extract_team(data):

  return data.HT.unique()

def extract_season(data):

  seasons = data.Season.value_counts().index.sort_values()

  return seasons

def set_totalscored_global(data, teams):

  data['TotalScoredHT'] = 0*data.GoalsScoredHT
  data['TotalScoredAT'] = 0*data.GoalsScoredHT
  data['TotalReceivedHT'] = 0*data.GoalsScoredHT
  data['TotalReceivedAT'] = 0*data.GoalsScoredHT

  for team in teams:

    indice_team = data[(data.HT == team)].index

    for j in indice_team[1:]:

      datatemp = data.loc[:j-1][(data.loc[:j-1].HT == team)]

      data.loc[j, 'TotalScoredHT'] = datatemp.GoalsScoredHT.sum()
      data.loc[j, 'TotalReceivedHT'] = datatemp.GoalsScoredAT.sum()

  for team in teams:

    indice_team = data[(data.AT == team)].index

    for j in indice_team[1:]:

      datatemp = data.loc[:j-1][(data.loc[:j-1].AT == team)]

      data.loc[j, 'TotalReceivedAT'] = datatemp.GoalsScoredHT.sum()
      data.loc[j, 'TotalScoredAT'] = datatemp.GoalsScoredAT.sum()

  return data

def set_WDL_global(data, teams):

  data['GoalsDiff'] = data.GoalsScoredHT - data.GoalsScoredAT

  data['OutcomeHT'] = data.GoalsDiff.map(set_outcome)
  data['OutcomeAT'] = ((-1)*data.GoalsDiff).map(set_outcome)

  data['WinsHT'] = 0*data.GoalsDiff
  data['DrawsHT'] = 0*data.GoalsDiff
  data['LossesHT'] = 0*data.GoalsDiff
  data['WinsAT'] = 0*data.GoalsDiff
  data['DrawsAT'] = 0*data.GoalsDiff
  data['LossesAT'] = 0*data.GoalsDiff

  for team in teams:

    datatemp_HT = data[(data.HT == team)]

    for j in datatemp_HT.index[1:]:

      data.loc[j, 'WinsHT'] = check_count('win', datatemp_HT.loc[:j-1].OutcomeHT)
      data.loc[j, 'DrawsHT'] = check_count('draw', datatemp_HT.loc[:j-1].OutcomeHT)
      data.loc[j, 'LossesHT'] = check_count('loss', datatemp_HT.loc[:j-1].OutcomeHT)

    datatemp_AT = data[(data.AT == team)]

    for j in datatemp_AT.index[1:]:

      data.loc[j, 'WinsAT'] = check_count('win', datatemp_AT.loc[:j-1].OutcomeAT)
      data.loc[j, 'DrawsAT'] = check_count('draw', datatemp_AT.loc[:j-1].OutcomeAT)
      data.loc[j, 'LossesAT'] = check_count('loss', datatemp_AT.loc[:j-1].OutcomeAT)

  return data

def set_globalpoints(data, teams):

  data['GlobalPointsHT'] = 0*data.GoalsScoredHT
  data['GlobalPointsAT'] = 0*data.GoalsScoredAT

  for team in teams:

    datatemp = data[(data.HT == team) | (data.AT == team)][['HT', 'AT', 'OutcomeHT', 'OutcomeAT']]

    for j in datatemp.index[1:]:

      datatemp_HT = datatemp[datatemp.HT == team].loc[:j-1].OutcomeHT
      datatemp_AT = datatemp[datatemp.AT == team].loc[:j-1].OutcomeAT

      recentHT = 3*datatemp_HT[datatemp_HT == 'win'].shape[0]+datatemp_HT[datatemp_HT == 'draw'].shape[0]
      recentAT = 3*datatemp_AT[datatemp_AT == 'win'].shape[0]+datatemp_AT[datatemp_AT == 'draw'].shape[0]

      if datatemp.loc[j, 'HT'] == team:

        data.loc[j, 'GlobalPointsHT'] = recentHT + recentAT

      elif datatemp.loc[j, 'AT'] == team:

        data.loc[j, 'GlobalPointsAT'] = recentHT + recentAT

  return data

def set_ranking(data, teams, seasons):

  data['RankingHT'] = 0*data.GlobalPointsHT
  data['RankingAT'] = 0*data.GlobalPointsAT

  for season in seasons:

    weeks_temp = data[data.Season == season].GameWeek.unique()

    for week in weeks_temp:

      datatemp = data[(data.Season == season) & (data.GameWeek == week)]

      datatemp_HT = datatemp[['HT', 'GlobalPointsHT']].rename(columns = {'HT' : 'Team', 'GlobalPointsHT' : 'Points'})
      datatemp_AT = datatemp[['AT', 'GlobalPointsAT']].rename(columns = {'AT' : 'Team', 'GlobalPointsAT' : 'Points'})

      data_rank = pd.concat([datatemp_HT, datatemp_AT], axis = 0)
      data_rank['rank'] = data_rank.Points.rank(ascending = False, method = 'min').astype('int')
      data_rank = data_rank.set_index('Team')

      for j in datatemp.index:

        data.loc[j,'RankingHT'] = data_rank.loc[data.loc[j,'HT'],'rank']
        data.loc[j,'RankingAT'] = data_rank.loc[data.loc[j,'AT'],'rank']

  return data

def set_avggoals_global(data, teams):

  data['AverageGoalsHT'] = 0*data.TotalScoredHT.astype('float')
  data['AverageGoalsAT'] = 0*data.TotalScoredAT.astype('float')

  for team in teams:

    datatemp = data[((data.HT == team) | (data.AT == team))]

    datatemp_HT = data[(data.HT == team)][['HT', 'TotalScoredHT']]
    datatemp_AT = data[(data.AT == team)][['AT', 'TotalScoredAT']]

    for j in datatemp_HT.index[1:]:

      matches = datatemp.loc[:j,].shape[0]
      recentHT = datatemp_HT.loc[j, 'TotalScoredHT']

      if datatemp_AT.loc[:j,].shape[0] == 0:

        data.loc[j, 'AverageGoalsHT'] = round(recentHT/matches,2)

      else:

        recentAT = list(datatemp_AT.loc[:j, 'TotalScoredAT'])[-1]
        data.loc[j, 'AverageGoalsHT'] = round((recentHT + recentAT)/matches,2)

    for j in datatemp_AT.index[1:]:

      matches = datatemp.loc[:j,].shape[0]
      recentAT = datatemp_AT.loc[j, 'TotalScoredAT']

      if datatemp_HT.loc[:j,].shape[0] == 0:

        data.loc[j, 'AverageGoalsAT'] = round(recentAT/matches,2)

      else:

        recentHT = list(datatemp_HT.loc[:j, 'TotalScoredHT'])[-1]
        data.loc[j, 'AverageGoalsAT'] = round((recentHT + recentAT)/matches,2)

  return data

def set_str_global(data, teams):

  data['OffStrHT'] = 0*data.TotalScoredHT.astype('int')
  data['OffStrAT'] = 0*data.TotalScoredAT.astype('int')
  data['DefStrHT'] = 0*data.TotalReceivedHT.astype('int')
  data['DefStrAT'] = 0*data.TotalReceivedAT.astype('int')

  for team in teams:

    datatemp = data[((data.HT == team) | (data.AT == team))][['HT', 'AT', 'GoalsScoredHT', 'GoalsScoredAT']]

    for j in datatemp.index[1:]:

      if datatemp[(datatemp.HT == team) & (datatemp.index < j)].shape[0] > 0:

        recent_scored_HT = datatemp[datatemp.HT == team].loc[:j-1, 'GoalsScoredHT'].sum()

      else:

        recent_scored_HT = 0

      if datatemp[(datatemp.AT == team) & (datatemp.index < j)].shape[0] > 0:

        recent_scored_AT = datatemp[datatemp.AT == team].loc[:j-1, 'GoalsScoredAT'].sum()

      else:

        recent_scored_AT = 0

      if datatemp[(datatemp.HT == team) & (datatemp.index < j)].shape[0] > 0:

        recent_received_HT = datatemp[datatemp.HT == team].loc[:j-1, 'GoalsScoredAT'].sum()

      else:

        recent_received_HT = 0

      if datatemp[(datatemp.AT == team) & (datatemp.index < j)].shape[0] > 0:

        recent_received_AT = datatemp[datatemp.AT == team].loc[:j-1, 'GoalsScoredHT'].sum()

      else:

        recent_received_AT = 0

      if datatemp.loc[j, 'HT'] == team:

        data.loc[j, 'OffStrHT'] = recent_scored_HT + recent_scored_AT
        data.loc[j, 'DefStrHT'] = -recent_received_HT - recent_received_AT

      elif datatemp.loc[j, 'AT'] == team:

        data.loc[j, 'OffStrAT'] = recent_scored_HT + recent_scored_AT
        data.loc[j, 'DefStrAT'] = -recent_received_HT - recent_received_AT

  return data

def set_factors_global(data, teams):

  data['WinFactorHT'] = 0*data.TotalScoredHT.astype('float')
  data['LossFactorHT'] = 0*data.TotalScoredHT.astype('float')
  data['DrawFactorHT'] = 0*data.TotalScoredHT.astype('float')

  data['WinFactorAT'] = 0*data.TotalScoredHT.astype('float')
  data['LossFactorAT'] = 0*data.TotalScoredHT.astype('float')
  data['DrawFactorAT'] = 0*data.TotalScoredHT.astype('float')

  for team in teams:

    datatemp = data[((data.HT == team) | (data.AT == team))]

    datatemp_HT = data[(data.HT == team)][['HT', 'OutcomeHT']]
    datatemp_AT = data[(data.AT == team)][['AT', 'OutcomeAT']]

    for j in datatemp_HT.index:

      if datatemp.loc[:j-1,].shape[0]>0:

        matches = datatemp.loc[:j-1,].shape[0]
        data.loc[j,'WinFactorHT'] = round((check_count('win', datatemp_HT.loc[:j-1,'OutcomeHT'])+check_count('win', datatemp_AT.loc[:j-1,'OutcomeAT']))/matches,2)
        data.loc[j,'DrawFactorHT'] = round((check_count('draw', datatemp_HT.loc[:j-1,'OutcomeHT'])+check_count('draw', datatemp_AT.loc[:j-1,'OutcomeAT']))/matches,2)
        data.loc[j,'LossFactorHT'] = round((check_count('loss', datatemp_HT.loc[:j-1,'OutcomeHT'])+check_count('loss', datatemp_AT.loc[:j-1,'OutcomeAT']))/matches,2)

    for j in datatemp_AT.index:

      if datatemp.loc[:j-1,].shape[0]>0:

        matches = datatemp.loc[:j-1,].shape[0]
        data.loc[j,'WinFactorAT'] = round((check_count('win', datatemp_HT.loc[:j-1,'OutcomeHT'])+check_count('win', datatemp_AT.loc[:j-1,'OutcomeAT']))/matches,2)
        data.loc[j,'DrawFactorAT'] = round((check_count('draw', datatemp_HT.loc[:j-1,'OutcomeHT'])+check_count('draw', datatemp_AT.loc[:j-1,'OutcomeAT']))/matches,2)
        data.loc[j,'LossFactorAT'] = round((check_count('loss', datatemp_HT.loc[:j-1,'OutcomeHT'])+check_count('loss', datatemp_AT.loc[:j-1,'OutcomeAT']))/matches,2)

  return data

def set_streaks_global(data, teams):

  data['StreakHT'] = (0 * data['WinFactorHT']).astype('int')
  data['StreakAT'] = (0 * data['WinFactorAT']).astype('int')

  for team in teams:

    datatemp = data[((data.HT == team) | (data.AT == team))][['HT', 'AT', 'OutcomeHT', 'OutcomeAT']]

    boolo = [int(datatemp.OutcomeHT.iloc[j-1] in ['win','draw']) if datatemp.HT.iloc[j-1] == team else int(datatemp.OutcomeAT.iloc[j-1] in ['win','draw']) for j in range(1,datatemp.shape[0])]

    streako = [extract_streak(boolo[:t+1]) for t in range(len(boolo))]

    data_streak = pd.DataFrame({'BoolOutcome' : boolo, 'StreakOutcome' : streako}, index = datatemp.index[1:])

    for j in datatemp.index[1:]:

      if data.loc[j, 'HT'] == team:

        data.loc[j, 'StreakHT'] = data_streak.loc[j, 'StreakOutcome']

      elif data.loc[j, 'AT'] == team:

        data.loc[j, 'StreakAT'] = data_streak.loc[j, 'StreakOutcome']

  return data

def set_value(data, teams, seasons):

  val = pd.read_csv('./valores.csv')

  val = val.rename(columns = {'Game Week' : 'GameWeek', 'Equipo' : 'Team'})

  val.Team = val.Team.replace(['cruz azul', 'america', 'toluca', 'guadalajara', 'pachuca', 'necaxa', 'monterrey',
                                  'san luis', 'tigres', 'pumas', 'tijuana', 'leon', 'santos', 'juarez', 'mazatlan',
                                  'atlas', 'puebla', 'queretaro'],
                              ['Cruz Azul', 'America', 'Toluca', 'Guadalajara', 'Pachuca', 'Necaxa', 'Monterrey',
                                'San Luis', 'Tigres UANL', 'Pumas UNAM', 'Tijuana', 'Leon', 'Santos Laguna',
                                'Juarez', 'Mazatlan', 'Atlas', 'Puebla', 'Queretaro'])

  val.Team = val.Team.replace(['Tigres', 'Pumas', 'Santos'],
                              ['Tigres UANL', 'Pumas UNAM', 'Santos Laguna'])

  val = val.loc[:899]

  val = set_dates(val)

  val = set_season_col(val)

  val = set_calendar(val)

  val = rebuild_calendar(val, seasons)

  val = input_gameweek(val)

  data['ValueHT'] = 0.0 * data.AverageGoalsHT
  data['ValueAT'] = 0.0 * data.AverageGoalsAT

  for season in seasons:

    for team in teams:

      datatemp_HT = data[(data.Season == season) & (data.HT == team)]

      for week in datatemp_HT.GameWeek.unique():

        datatemp_HT_week = datatemp_HT[datatemp_HT.GameWeek == week]
        valtemp = val[(val.Season == season) & ((val.Team == team) & (val.GameWeek == week))].set_index('Team')

        for j in datatemp_HT_week.index:

          if team in valtemp.index:

            data.loc[j,'ValueHT'] = valtemp.loc[team, 'Total']

      datatemp_AT = data[(data.Season == season) & (data.AT == team)]

      for week in datatemp_AT.GameWeek.unique():

        datatemp_AT_week = datatemp_AT[datatemp_AT.GameWeek == week]
        valtemp = val[(val.Season == season) & ((val.Team == team) & (val.GameWeek == week))].set_index('Team')

        for j in datatemp_AT_week.index:

          if team in valtemp.index:

            data.loc[j,'ValueAT'] = valtemp.loc[team, 'Total']

  return data

def set_features_global(data, teams, seasons):

  data = set_totalscored_global(data, teams)
  data = set_WDL_global(data, teams)
  data = set_globalpoints(data, teams)
  data = set_ranking(data, teams, seasons)
  data = set_avggoals_global(data, teams)
  data = set_str_global(data, teams)
  data = set_factors_global(data, teams)
  data = set_streaks_global(data, teams)
  data = set_value(data, teams, seasons)

  data = data[['date_GMT', 'Season', 'GameWeek', 'CalendarWeek', 'HT', 'AT', 'TotalScoredHT', 'TotalScoredAT', 'TotalReceivedHT',
              'TotalReceivedAT', 'GlobalPointsHT', 'GlobalPointsAT','WinsHT', 'DrawsHT', 'LossesHT', 'WinsAT', 'DrawsAT', 'LossesAT',
              'RankingHT', 'RankingAT', 'AverageGoalsHT', 'AverageGoalsAT', 'OffStrHT', 'OffStrAT', 'DefStrHT',
              'DefStrAT', 'WinFactorHT', 'DrawFactorHT', 'LossFactorHT', 'WinFactorAT', 'DrawFactorAT', 'LossFactorAT',
              'StreakHT', 'StreakAT', 'ValueHT', 'ValueAT', 'OutcomeHT']]

  data = data.rename(columns = {'OutcomeHT' : 'Outcome'})

  data.Outcome = data.Outcome.map(lambda x: (1)*(x == 'win') + 0*(x == 'draw') + (-1)*(x == 'loss'))

  return data

### Funciones de preprocesamiento

def prepro_data(data):

  from sklearn.preprocessing import StandardScaler
  from sklearn.preprocessing import OneHotEncoder

  scaler = StandardScaler()

  data1 = data.drop(columns = ['HT', 'AT', 'Outcome'])

  scaler.fit(data1)

  data2 = scaler.fit_transform(data1)

  data2 = pd.DataFrame(data2, columns = data1.columns)

  data2 = pd.merge(left = data[['date_GMT', 'HT', 'AT', 'Outcome']], right = data2, how = 'inner', on = data.index)

  data2 = pd.get_dummies(data = data2, prefix = ['HT', 'AT'], drop_first = True)

  X = data2.drop(columns = ['Outcome'])
  y = data2.Outcome

  return X, y