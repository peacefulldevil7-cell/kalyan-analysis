cat << 'EOF' > scraper.py
import json
import re
from datetime import datetime
import requests
from bs4 import BeautifulSoup

URL = "https://sattamatka.so"
HEADERS = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36"}

def clean_digits(text):
    return "".join(re.findall(r"\d", text))

def fetch_chart():
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    
    weeks = []
    days_map = ["MON", "TUE", "WED", "THU", "FRI", "SAT"]
    
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"])
        if len(cells) < 7:
            continue
        date_text = cells[0].get_text(" ", strip=True)
        if not re.search(r"\d{2}/\d{2}/\d{2}", date_text):
            continue
            
        week_data = {"week": date_text, "days": []}
        for idx in range(1, min(7, len(cells))):
            cell = cells[idx]
            raw = cell.get_text(" ", strip=True)
            if "*" in raw or "✪" in raw or not re.search(r"\d", raw):
                week_data["days"].append({"day": days_map[idx-1], "holiday": True})
                continue
            
            # Extract numbers from cell layout (Open Patti, Jodi, Close Patti)
            nums = re.findall(r"\d+", raw)
            joined = "".join(nums)
            open_p, jodi, close_p = "", "", ""
            if len(joined) == 8:
                open_p, jodi, close_p = joined[:3], joined[3:5], joined[5:8]
            elif len(nums) >= 3:
                # Handle vertical digit stacking
                mid_idx = len(nums) // 2
                jodi = nums[mid_idx] if len(nums[mid_idx]) == 2 else joined[3:5]
                open_p = joined[:3]
                close_p = joined[-3:]
            else:
                jodi = joined[:2]
                
            week_data["days"].append({
                "day": days_map[idx-1],
                "holiday": False,
                "open": open_p,
                "jodi": jodi,
                "close": close_p
            })
        if week_data["days"]:
            weeks.append(week_data)
            
    output = {
        "updated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "total_weeks": len(weeks),
        "weeks": weeks
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    print(f"Saved {len(weeks)} weeks to data.json")

if __name__ == "__main__":
    fetch_chart()
EOF
