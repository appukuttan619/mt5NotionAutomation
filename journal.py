import os
import requests
from bs4 import BeautifulSoup

# Load secrets from GitHub Actions Environment Variables
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28"
}

def parse_mt5_report(file_path):
    """Parses the MT5 XML/HTML export and returns a list of trade dictionaries."""
    with open(file_path, 'r', encoding='utf-8') as file:
        soup = BeautifulSoup(file, 'html.parser')
    
    trades = []
    # MT5 wraps trades in table rows <tr>. We look for rows containing trade data.
    # Note: You may need to tweak the indexing based on your exact MT5 column layout.
    for row in soup.find_all('tr'):
        cols = row.find_all('td')
        if len(cols) >= 10: # Ensures it's a data row, not a header
            try:
                trade = {
                    "Ticket": cols[0].text.strip(),
                    "Type": cols[2].text.strip(), # Buy or Sell
                    "Volume": float(cols[3].text.strip()),
                    "Symbol": cols[4].text.strip(),
                    "Profit": float(cols[-1].text.strip().replace(' ', ''))
                }
                # Filter out canceled orders or balance deposits
                if trade["Type"] in ["buy", "sell"]:
                    trades.append(trade)
            except ValueError:
                continue # Skips header rows or malformed data
    return trades

def push_to_notion(trade):
    """Sends a single parsed trade to the Notion API."""
    url = "https://api.notion.com/v1/pages"
    
    payload = {
        "parent": {"database_id": DATABASE_ID},
        "properties": {
            "Ticket": {"title": [{"text": {"content": trade["Ticket"]}}]},
            "Symbol": {"rich_text": [{"text": {"content": trade["Symbol"]}}]},
            "Type": {"select": {"name": trade["Type"].capitalize()}},
            "Volume": {"number": trade["Volume"]},
            "Profit": {"number": trade["Profit"]}
        }
    }
    
    response = requests.post(url, headers=HEADERS, json=payload)
    if response.status_code == 200:
        print(f"Successfully logged Trade {trade['Ticket']}")
    else:
        print(f"Error logging {trade['Ticket']}: {response.text}")

if __name__ == "__main__":
    report_file = "Report.xml" # The file you will upload to GitHub
    print("Parsing MT5 Report...")
    closed_trades = parse_mt5_report(report_file)
    
    print(f"Found {len(closed_trades)} trades. Syncing to Notion...")
    for trade in closed_trades:
        push_to_notion(trade)
    
    print("Sync complete.")