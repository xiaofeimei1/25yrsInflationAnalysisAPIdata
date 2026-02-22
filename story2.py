#DATA608 Story2, XiaoFei Mei 2/22/26

import os
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dotenv import load_dotenv  # Fixed: was load_dotensej
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px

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

#CPI data
cpi = get_fred_data('CPIAUCSL', 'cpi')

# Unemployment Rate
unemployment = get_bls_data('LNS14000000', 'unemployment_rate')

# Check Fed Funds data structure
if fed_funds is not None:
    print("\n" + "="*40)
    print("FED FUNDS RATE DATA STRUCTURE")
    print(f"Shape: {fed_funds.shape}")
    print(f"Columns: {list(fed_funds.columns)}")
    print(f"Data types:\n{fed_funds.dtypes}")
    print(fed_funds.head(3))
    print(f"Date range: {fed_funds['date'].min()} to {fed_funds['date'].max()}")

#  CPI data structure
if cpi is not None:
    print("\n" + "="*40)
    print("CPI DATA STRUCTURE")
    print(f"Shape: {cpi.shape}")
    print(f"Columns: {list(cpi.columns)}")
    print(f"Data types:\n{cpi.dtypes}")
    print(cpi.head(3))
    print(f"Date range: {cpi['date'].min()} to {cpi['date'].max()}")

# Unemployment data structure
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

    df = df.sort_values('date').reset_index(drop=True)
    
    # Calculate inflation rate
    df['inflation_rate'] = df['cpi'].pct_change(periods=12) * 100
    df = df.dropna()
    
    # Check combined data 
    print("\n" + "="*40)
    print("COMBINED DATAFRAME STRUCTURE")
    print(f"Shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"Data types:\n{df.dtypes}")
    print(df.head(3))
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(df[['fed_funds_rate', 'inflation_rate', 'unemployment_rate']].describe())



# plot Time Series 

# Create subplots
fig1 = make_subplots(
    rows=3, cols=1,
    subplot_titles=(
        '<b>Federal Funds Rate</b> - The Fed\'s Primary Tool',
        '<b>Inflation Rate</b> - Price Stability Mandate (Target: 2%)',
        '<b>Unemployment Rate</b> - Maximum Employment Mandate'
    ),
    shared_xaxes=True,
    vertical_spacing=0.1,
    row_heights=[0.33, 0.33, 0.33]
)

# Fed Funds Rate trace
fig1.add_trace(
    go.Scatter(
        x=df['date'],
        y=df['fed_funds_rate'],
        name='Fed Funds Rate',
        line=dict(color='blue', width=2),
        hovertemplate='<b>Date</b>: %{x|%Y-%m}<br><b>Rate</b>: %{y:.2f}%<extra>Fed Funds Rate</extra>'
    ),
    row=1, col=1
)

#Inflation Rate trace
fig1.add_trace(
    go.Scatter(
        x=df['date'],
        y=df['inflation_rate'],
        name='Inflation Rate',
        line=dict(color='red', width=2),
        hovertemplate='<b>Date</b>: %{x|%Y-%m}<br><b>Inflation</b>: %{y:.2f}%<extra>CPI YoY</extra>'
    ),
    row=2, col=1
)

# target zone for inflation
fig1.add_hrect(
    y0=1.5, y1=2.5,
    line_width=0,
    fillcolor="green",
    opacity=0.2,
    row=2, col=1,
    name="Target Zone"
)

# Add target line
fig1.add_hline(
    y=2, 
    line_dash="dash", 
    line_color="darkgreen",
    line_width=1,
    row=2, col=1,
    annotation_text="Fed Target (2%)",
    annotation_position="top right"
)

# Unemployment Rate trace
fig1.add_trace(
    go.Scatter(
        x=df['date'],
        y=df['unemployment_rate'],
        name='Unemployment Rate',
        line=dict(color='purple', width=2),
        hovertemplate='<b>Date</b>: %{x|%Y-%m}<br><b>Unemployment</b>: %{y:.2f}%<extra>Unemployment Rate</extra>'
    ),
    row=3, col=1
)

# full employment threshold
fig1.add_hline(
    y=5, 
    line_dash="dash", 
    line_color="darkorange",
    line_width=1,
    row=3, col=1,
    annotation_text="Full Employment (~5%)",
    annotation_position="top right"
)

# Update layout
fig1.update_layout(
    title={
        'text': "<b>Has the Fed Fulfilled Its Dual Mandate? (Last 25 Years)</b>",
        'y':0.98,
        'x':0.5,
        'xanchor': 'center',
        'yanchor': 'top',
        'font': dict(size=20)
    },
    height=900,
    showlegend=True,
    hovermode='x unified',
    template='plotly_white'
)

# Update axes labels
fig1.update_xaxes(title_text="Date", row=3, col=1)
fig1.update_yaxes(title_text="Rate (%)", row=1, col=1)
fig1.update_yaxes(title_text="Rate (%)", row=2, col=1)
fig1.update_yaxes(title_text="Rate (%)", row=3, col=1)

# Add range slider
fig1.update_xaxes(rangeslider_visible=True)

fig1.show()

# ============================================================
# VISUALIZATION 2: Scatter Plot Matrix (Relationship Analysis)
# ============================================================

# Create a year column for coloring
df_year = df.copy()
df_year['year'] = df_year['date'].dt.year

# Create scatter matrix
fig2 = px.scatter_matrix(
    df_year,
    dimensions=['fed_funds_rate', 'inflation_rate', 'unemployment_rate'],
    color='year',
    title="<b>Relationships Between Fed Funds, Inflation, and Unemployment</b>",
    labels={
        'fed_funds_rate': 'Fed Funds Rate (%)',
        'inflation_rate': 'Inflation Rate (%)',
        'unemployment_rate': 'Unemployment Rate (%)'
    },
    opacity=0.6,
    color_continuous_scale='Viridis'
)

fig2.update_layout(
    height=800,
    width=800,
    title_font_size=16,
    template='plotly_white'
)

fig2.show()

# ============================================================
# VISUALIZATION 3: Performance Dashboard (Meeting Targets)
# ============================================================

# Create a dataframe with performance metrics
df['year'] = df['date'].dt.year
yearly_performance = df.groupby('year').agg({
    'inflation_rate': 'mean',
    'unemployment_rate': 'mean',
    'fed_funds_rate': 'mean'
}).reset_index()

# Determine if targets were met
yearly_performance['inflation_target_met'] = yearly_performance['inflation_rate'].between(1.5, 2.5)
yearly_performance['unemployment_target_met'] = yearly_performance['unemployment_rate'] < 5
yearly_performance['both_met'] = yearly_performance['inflation_target_met'] & yearly_performance['unemployment_target_met']

# Create the dashboard
fig3 = make_subplots(
    rows=2, cols=2,
    subplot_titles=(
        '<b>Inflation Rate by Year</b>',
        '<b>Unemployment Rate by Year</b>',
        '<b>Fed Funds Rate by Year</b>',
        '<b>Years Meeting Both Mandates</b>'
    ),
    specs=[
        [{'type': 'bar'}, {'type': 'bar'}],
        [{'type': 'bar'}, {'type': 'pie'}]
    ]
)

# Inflation by year
colors_inflation = ['green' if met else 'red' for met in yearly_performance['inflation_target_met']]
fig3.add_trace(
    go.Bar(
        x=yearly_performance['year'],
        y=yearly_performance['inflation_rate'],
        name='Inflation Rate',
        marker_color=colors_inflation,
        hovertemplate='<b>Year</b>: %{x}<br><b>Inflation</b>: %{y:.2f}%<br><b>Target Met</b>: %{customdata}<extra></extra>',
        customdata=['✓' if met else '✗' for met in yearly_performance['inflation_target_met']]
    ),
    row=1, col=1
)

# Add target line
fig3.add_hline(y=2, line_dash="dash", line_color="green", row=1, col=1)

# Unemployment by year
colors_unemp = ['green' if met else 'orange' for met in yearly_performance['unemployment_target_met']]
fig3.add_trace(
    go.Bar(
        x=yearly_performance['year'],
        y=yearly_performance['unemployment_rate'],
        name='Unemployment Rate',
        marker_color=colors_unemp,
        hovertemplate='<b>Year</b>: %{x}<br><b>Unemployment</b>: %{y:.2f}%<br><b>Target Met</b>: %{customdata}<extra></extra>',
        customdata=['✓' if met else '✗' for met in yearly_performance['unemployment_target_met']]
    ),
    row=1, col=2
)

# Add target line
fig3.add_hline(y=5, line_dash="dash", line_color="orange", row=1, col=2)

# Fed Funds by year
fig3.add_trace(
    go.Bar(
        x=yearly_performance['year'],
        y=yearly_performance['fed_funds_rate'],
        name='Fed Funds Rate',
        marker_color='blue',
        hovertemplate='<b>Year</b>: %{x}<br><b>Fed Funds</b>: %{y:.2f}%<extra></extra>'
    ),
    row=2, col=1
)

# Pie chart showing performance
met_count = yearly_performance['both_met'].sum()
not_met_count = len(yearly_performance) - met_count

fig3.add_trace(
    go.Pie(
        labels=['Met Both', 'Missed'],  # Shorter labels
        values=[met_count, not_met_count],
        marker_colors=['green', 'red'],
        textinfo='label+percent',
        textfont=dict(size=11),
        textposition='auto',
        hole=0.4,
        insidetextorientation='horizontal',
        hovertemplate='<b>%{label}</b><br>Years: %{value}<br>Percentage: %{percent}<extra></extra>',
        direction='clockwise',
        sort=False
    ),
    row=2, col=2
)

# Adjust the subplot title position
fig3.layout.annotations[3].update(y=0.38)  # Move the pie chart title down

# Update layout
fig3.update_layout(
    title={
        'text': "<b>Annual Performance Dashboard: Fed's Dual Mandate</b>",
        'y':0.98,
        'x':0.5,
        'xanchor': 'center',
        'yanchor': 'top',
        'font': dict(size=18)
    },
    height=850,  # Slightly taller
    showlegend=False,
    template='plotly_white',
    hovermode='x unified'
)


# Summary Dashboard

# Calculate summary statistics
total_years = len(yearly_performance)
years_both_met = yearly_performance['both_met'].sum()
years_inflation_met = yearly_performance['inflation_target_met'].sum()
years_unemployment_met = yearly_performance['unemployment_target_met'].sum()

# Create a summary figure
fig5 = go.Figure()

# Add gauge charts for overall performance
fig5 = make_subplots(
    rows=2, cols=3,
    specs=[
        [{'type': 'indicator'}, {'type': 'indicator'}, {'type': 'indicator'}],
        [{'type': 'indicator'}, {'type': 'indicator'}, {'type': 'indicator'}]
    ],
    subplot_titles=(
        'Inflation Target Met', 'Unemployment Target Met', 'Both Mandates Met',
        'Avg Inflation', 'Avg Unemployment', 'Avg Fed Funds'
    )
)

# Inflation target
fig5.add_trace(
    go.Indicator(
        mode="gauge+number+delta",
        value=years_inflation_met,
        title={'text': f"Years Met ({total_years} total)"},
        delta={'reference': total_years/2},
        gauge={
            'axis': {'range': [None, total_years]},
            'bar': {'color': "green"},
            'steps': [
                {'range': [0, total_years/3], 'color': "red"},
                {'range': [total_years/3, 2*total_years/3], 'color': "yellow"},
                {'range': [2*total_years/3, total_years], 'color': "green"}
            ],
            'threshold': {
                'line': {'color': "darkgreen", 'width': 4},
                'thickness': 0.75,
                'value': total_years * 0.6
            }
        }
    ),
    row=1, col=1
)

# Unemployment target
fig5.add_trace(
    go.Indicator(
        mode="gauge+number+delta",
        value=years_unemployment_met,
        title={'text': f"Years Met ({total_years} total)"},
        delta={'reference': total_years/2},
        gauge={
            'axis': {'range': [None, total_years]},
            'bar': {'color': "orange"},
            'steps': [
                {'range': [0, total_years/3], 'color': "red"},
                {'range': [total_years/3, 2*total_years/3], 'color': "yellow"},
                {'range': [2*total_years/3, total_years], 'color': "green"}
            ],
            'threshold': {
                'line': {'color': "darkorange", 'width': 4},
                'thickness': 0.75,
                'value': total_years * 0.6
            }
        }
    ),
    row=1, col=2
)

# Both mandates
fig5.add_trace(
    go.Indicator(
        mode="gauge+number+delta",
        value=years_both_met,
        title={'text': f"Years Met ({total_years} total)"},
        delta={'reference': total_years/2},
        gauge={
            'axis': {'range': [None, total_years]},
            'bar': {'color': "purple"},
            'steps': [
                {'range': [0, total_years/3], 'color': "red"},
                {'range': [total_years/3, 2*total_years/3], 'color': "yellow"},
                {'range': [2*total_years/3, total_years], 'color': "green"}
            ],
            'threshold': {
                'line': {'color': "darkviolet", 'width': 4},
                'thickness': 0.75,
                'value': total_years * 0.4
            }
        }
    ),
    row=1, col=3
)

# Average values
fig5.add_trace(
    go.Indicator(
        mode="number",
        value=df['inflation_rate'].mean(),
        number={'suffix': "%", 'font': {'color': 'red', 'size': 40}},
        title={'text': "Avg Inflation Rate"}
    ),
    row=2, col=1
)

fig5.add_trace(
    go.Indicator(
        mode="number",
        value=df['unemployment_rate'].mean(),
        number={'suffix': "%", 'font': {'color': 'purple', 'size': 40}},
        title={'text': "Avg Unemployment Rate"}
    ),
    row=2, col=2
)

fig5.add_trace(
    go.Indicator(
        mode="number",
        value=df['fed_funds_rate'].mean(),
        number={'suffix': "%", 'font': {'color': 'blue', 'size': 40}},
        title={'text': "Avg Fed Funds Rate"}
    ),
    row=2, col=3
)

fig5.update_layout(
    title={
        'text': "<b>FINAL ANSWER: Has the Fed Fulfilled Its Mandate?</b>",
        'y':0.98,
        'x':0.5,
        'xanchor': 'center',
        'yanchor': 'top',
        'font': dict(size=24)
    },
    height=700,
    template='plotly_white'
)

fig5.show()

 

fig1.write_html("fed_mandate_timeseries.html")

fig2.write_html("fed_mandate_scatter_matrix.html")

fig3.write_html("fed_mandate_dashboard.html")

fig5.write_html("fed_mandate_summary.html")

fig1.write_image("fed_mandate_timeseries.png", width=1200, height=800, scale=2)
fig2.write_image("fed_mandate_scatter_matrix.png", width=1000, height=1000, scale=2)
fig3.write_image("fed_mandate_dashboard.png", width=1400, height=900, scale=2)

