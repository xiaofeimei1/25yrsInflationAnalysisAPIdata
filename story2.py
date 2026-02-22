import os
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dotenv import load_dotenv  # Fixed: was load_dotensej
import matplotlib.pyplot as plt
import seaborn as sns

# first I load API key into environamental variable to be used later instead of showing actual key in code                                                                                                                                               set both API key into environment variables to replace showing password in code. 
load_dotenv()

# Get API keys
FRED_API_KEY = os.getenv('FRED_API_KEY')
BLS_API_KEY = os.getenv('BLS_API_KEY')

# Check if keys exist
if not FRED_API_KEY:
    raise ValueError("FRED_API_KEY not found in environment variables!")
if not BLS_API_KEY:
    raise ValueError("BLS_API_KEY not found in environment variables!")

# Calculate date range (last 25 years)
end_date = datetime.now()
start_date = end_date - timedelta(days=25*365)

def get_fred_data(series_id, series_name):
    url = "https://api.stlouisfed.org/fred/series/observations"
    
    params = {
        'series_id': series_id,
        'api_key': FRED_API_KEY,
        'file_type': 'json',
        'observation_start': start_date.strftime('%Y-%m-%d'),
        'observation_end': end_date.strftime('%Y-%m-%d')
    }
    
    try:
        print(f"Fetching {series_name} from FRED...")
        response = requests.get(url, params=params)
        response.raise_for_status()  
        
        data = response.json()
        
        # Convert to DataFrame
        df = pd.DataFrame(data['observations'])
        df['date'] = pd.to_datetime(df['date'])
        df['value'] = pd.to_numeric(df['value'], errors='coerce')
        
        # Remove rows with missing values
        df = df.dropna(subset=['value'])
        
        df = df.rename(columns={'value': series_name})
        return df[['date', series_name]]
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from FRED: {e}")
        return None
    except ValueError as e:
        print(f"Error parsing data: {e}")
        return None

def get_bls_data(series_id, series_name):
    url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
    
    headers = {'Content-type': 'application/json'}
    #only year from BLS's data
    payload = {
        "seriesid": [series_id],
        "startyear": str(start_date.year),
        "endyear": str(end_date.year),
        "registrationkey": BLS_API_KEY
    }
    
    try:
        print(f"Fetching {series_name} from BLS...")
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()
        
        data = response.json()
        
        records = []
        for series in data['Results']['series']:
            for item in series['data']:
                # Convert BLS period to date
                year = item['year']
                period = item['period']
                if period.startswith('M'):
                    month = period[1:]
                    date_str = f"{year}-{month}-01"
                    records.append({
                        'date': pd.to_datetime(date_str),
                        series_name: float(item['value'])
                    })
        
        df = pd.DataFrame(records)
        print(f"✓ Retrieved {len(df)} observations")
        return df
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from BLS: {e}")
        return None
    except (ValueError, KeyError) as e:
        print(f"Error parsing BLS data: {e}")
        return None

#Fed Funds rate
fed_funds = get_fred_data('FEDFUNDS', 'fed_funds_rate')

#  CPI data
cpi = get_fred_data('CPIAUCSL', 'cpi')

#  Unemployment Rate
unemployment = get_bls_data('LNS14000000', 'unemployment_rate')

# 1. Check Fed Funds data structure
if fed_funds is not None:
    print("\n" + "="*40)
    print("FED FUNDS RATE DATA STRUCTURE")
    print(f"Shape: {fed_funds.shape}")
    print(f"Columns: {list(fed_funds.columns)}")
    print(f"Data types:\n{fed_funds.dtypes}")
    print(fed_funds.head(3))
    print(f"Date range: {fed_funds['date'].min()} to {fed_funds['date'].max()}")

# 2. Check CPI data structure
if cpi is not None:
    print("\n" + "="*40)
    print("CPI DATA STRUCTURE")
    print(f"Shape: {cpi.shape}")
    print(f"Columns: {list(cpi.columns)}")
    print(f"Data types:\n{cpi.dtypes}")
    print(cpi.head(3))
    print(f"Date range: {cpi['date'].min()} to {cpi['date'].max()}")

# 3. Check Unemployment data structure
if unemployment is not None:
    print("\n" + "="*40)
    print("UNEMPLOYMENT DATA STRUCTURE")
    print(f"Shape: {unemployment.shape}")
    print(f"Columns: {list(unemployment.columns)}")
    print(f"Data types:\n{unemployment.dtypes}")
    print(unemployment.head(3))
    print(f"Date range: {unemployment['date'].min()} to {unemployment['date'].max()}")


# Merge the dataframes
if fed_funds is not None and cpi is not None and unemployment is not None:
    # Merge step by step
    df_temp = fed_funds.merge(cpi, on='date', how='outer')
    df = df_temp.merge(unemployment, on='date', how='outer')
    
    # Sort by date
    df = df.sort_values('date').reset_index(drop=True)
    
    # Calculate inflation rate
    df['inflation_rate'] = df['cpi'].pct_change(periods=12) * 100
    
    # Drop rows with missing values
    df = df.dropna()
    
    # 4. Check combined data structure
    print("\n" + "="*40)
    print("COMBINED DATAFRAME STRUCTURE")
    print(f"Shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"Data types:\n{df.dtypes}")
    print(df.head(3))
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"\nQuick stats:")
    print(df[['fed_funds_rate', 'inflation_rate', 'unemployment_rate']].describe())

