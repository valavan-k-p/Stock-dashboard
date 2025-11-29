from flask import Flask, render_template, jsonify, request
import yfinance as yf
import pandas as pd
import numpy as np

app = Flask(__name__)

# --- 1. Fetch List for Sidebar ---
@app.route('/api/market_watch')
def get_market_watch():
    tickers = {
        '^NSEI': 'NIFTY 50', '^NSEBANK': 'BANK NIFTY',
        'RELIANCE.NS': 'RELIANCE', 'TATASTEEL.NS': 'TATA STEEL',
        'HDFCBANK.NS': 'HDFC BANK', 'INFY.NS': 'INFOSYS',
        'CL=F': 'CRUDE OIL', 'GC=F': 'GOLD'
    }
    
    data = []
    for symbol, name in tickers.items():
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1d")
            if not hist.empty:
                price = round(hist['Close'].iloc[-1], 2)
                prev_close = round(hist['Open'].iloc[-1], 2)
                change = round(price - prev_close, 2)
                pct = round((change / prev_close) * 100, 2)
                color = "green" if change >= 0 else "red"
                data.append({'symbol': symbol, 'name': name, 'price': price, 'change': change, 'pct': pct, 'color': color})
        except: pass     
    return jsonify(data)

# --- 2. Fetch Chart Data (Dynamic Timeframe) ---
@app.route('/api/chart/<path:symbol>')
def get_chart_data(symbol):
    try:
        # Get timeframe from the URL parameter (default to 5m)
        interval = request.args.get('interval', '5m')
        
        # Logic to decide how much history to fetch based on interval
        period = "5d" # Default for intraday
        if interval == "1m": period = "1d"
        elif interval == "5m": period = "5d"
        elif interval == "15m": period = "5d"
        elif interval == "1h": period = "1mo"
        elif interval == "1d": period = "1y"

        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval)
        
        if df.empty: return jsonify({'error': 'No data found'})

        # Calculate SMA 20
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df = df.dropna() # Remove empty rows to fix zooming
        
        # Format dates
        # If it's intraday, show Time. If daily, show Date.
        if interval in ['1m', '5m', '15m', '1h']:
            df.index = df.index.strftime('%Y-%m-%d %H:%M')
        else:
            df.index = df.index.strftime('%Y-%m-%d')
        
        return jsonify({
            'dates': df.index.tolist(),
            'open': df['Open'].tolist(),
            'high': df['High'].tolist(),
            'low': df['Low'].tolist(),
            'close': df['Close'].tolist(),
            'sma': df['SMA_20'].tolist(),
            'symbol': symbol,
            'interval': interval
        })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/')
def home():
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)