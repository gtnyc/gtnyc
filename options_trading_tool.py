import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# 1. Request input for Ticker
ticker_symbol = input("Enter Ticker (e.g., TSLA): ").upper()
ticker = yf.Ticker(ticker_symbol)

# Get current price for strike centering
current_price = ticker.fast_info['lastPrice']
print(f"Current Price of {ticker_symbol}: ${current_price:.2f}")

# 2. Download option expirations over the next 60 days
all_expirations = ticker.options
today = datetime.now()
sixty_days_out = today + timedelta(days=60)

valid_expirations = [d for d in all_expirations if today <= datetime.strptime(d, '%Y-%m-%d') <= sixty_days_out]

if not valid_expirations:
    print("No expirations found within the next 60 days.")
else:
    print(f"\nAvailable expirations within 60 days: {valid_expirations}")

    # 3. Request input option expiration date in mmddyy
    user_exp_input = input(f"Enter an expiration date from the list above (format mmddyy): ")

    try:
        # Convert mmddyy to YYYY-MM-DD
        exp_date_obj = datetime.strptime(user_exp_input, '%m%d%y')
        formatted_exp = exp_date_obj.strftime('%Y-%m-%d')

        if formatted_exp in valid_expirations:
            opts = ticker.option_chain(formatted_exp)
            all_strikes = pd.concat([opts.calls['strike'], opts.puts['strike']]).unique()
            all_strikes.sort()

            # 4. Find 30 strike prices (15 above, 15 below current price)
            idx = all_strikes.searchsorted(current_price)
            start_idx = max(0, idx - 15)
            end_idx = min(len(all_strikes), idx + 15)

            selected_strikes = all_strikes[start_idx:end_idx]
            print(f"\n30 strikes around current price: {selected_strikes.tolist()}")

            # 5. Request input for strike, type, and contracts
            chosen_strike = float(input("Enter a strike price from the list: "))
            type_input = input("Enter 'c' for call or 'p' for put: ").lower().strip()
            num_contracts = float(input("Enter number of contracts: "))

            if type_input in ['c', 'call']:
                df = opts.calls
                option_type_str = "call"
            elif type_input in ['p', 'put']:
                df = opts.puts
                option_type_str = "put"
            else:
                df = pd.DataFrame()
                print("Invalid option type.")

            if not df.empty:
                # Find neighbor strikes
                strike_list = sorted(df['strike'].unique())
                if chosen_strike in strike_list:
                    c_idx = strike_list.index(chosen_strike)
                    # Get index of strike below and strike above if they exist
                    target_strikes = [strike_list[i] for i in range(max(0, c_idx-1), min(len(strike_list), c_idx+2))]

                    rows = df[df['strike'].isin(target_strikes)].copy()

                    # Calculations for the group
                    days_remaining = (exp_date_obj - today).days
                    if days_remaining <= 0: days_remaining = 1

                    rows['contracts'] = num_contracts
                    rows['premium'] = num_contracts * 100 * rows['lastPrice']
                    rows['days_remaining'] = days_remaining
                    rows['cushion'] = (1 - (current_price / rows['strike'])).apply(lambda x: f"{x:.1%}")
                    rows['capital'] = num_contracts * 100 * rows['strike']
                    rows['return/month'] = (rows['lastPrice'] / rows['strike'] / days_remaining * 30).apply(lambda x: f"{x:.1%}")
                    rows['return/capital'] = (rows['premium'] / rows['capital']).apply(lambda x: f"{x:.1%}")

                    results = rows[['strike', 'bid', 'ask', 'lastPrice', 'contracts', 'premium', 'days_remaining', 'cushion', 'capital', 'return/month', 'return/capital']]

                    print(f"\n--- Analysis for {ticker_symbol} {option_type_str} ({formatted_exp}) around strike ${chosen_strike} ---")
                    print(results.set_index('strike').to_string())
                else:
                    print("Strike not found in the downloaded data.")
        else:
            print(f"Expiration {formatted_exp} not found in the valid 60-day list.")
    except Exception as e:
        print(f"Error: {e}")
