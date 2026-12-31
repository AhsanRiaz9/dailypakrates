# 🇵🇰 DailyPakRates — Automated Daily Market Rates API & Blogger System

An automated, zero-cost backend and frontend system that scrapes daily Pakistani market prices (**Sabzi Mandi, Construction Material/Sariya, and Cars/Petrol**), cleans and validates them using **Google Gemini API**, updates separate JSON endpoints via **GitHub Actions**, and renders live responsive tables on **Blogger (`https://blogspot.com`)**.

---

## 🏗️ System Architecture

```text
[Pakistani Rate Portals]
        │ (Scrape via Python)
        ▼
[Google Gemini Flash-Lite API] ──► (Validates & formats clean JSON)
        │
        ▼
[GitHub Actions (Cron Schedule)] ──► Auto-commits to `data/*.json`
        │
        ▼
[jsDelivr Free CDN] ──► Serves fast JSON endpoints
        │
        ▼
[Blogger (https://blogspot.com)] ──► Fetches & renders live HTML tables
```

---

## 📂 Repository Structure

```text
dailypakrates/
├── .github/
│   └── workflows/
│       └── daily_update.yml     # Automated schedule & auto-push workflow
├── data/
│   ├── sabzi.json               # Daily Sabzi, Fruit & Chicken rates
│   ├── sariya.json              # Daily Steel (Sariya) & Cement rates
│   └── cars.json                # New Car & Petrol/Diesel prices
├── blogger/
│   ├── blogger_sabzi.html       # Paste into Blogger Sabzi Mandi page
│   ├── blogger_sariya.html      # Paste into Blogger Sariya/Cement page
│   └── blogger_cars.html        # Paste into Blogger Cars/Petrol page
├── update_rates.py              # Main Python scraper + Gemini AI parser
├── requirements.txt             # Python dependencies
└── README.md                    # Project documentation
```

---

## 🔗 Live JSON API Endpoints (via jsDelivr CDN)

Replace `AhsanRiaz9` with your GitHub username inside the Blogger HTML snippets:

* **Sabzi Mandi Rates:**  
  `https://cdn.jsdelivr.net/gh/AhsanRiaz9/dailypakrates@main/data/sabzi.json`
* **Sariya & Construction Rates:**  
  `https://cdn.jsdelivr.net/gh/AhsanRiaz9/dailypakrates@main/data/sariya.json`
* **Cars & Petrol Prices:**  
  `https://cdn.jsdelivr.net/gh/AhsanRiaz9/dailypakrates@main/data/cars.json`

---

## ⏰ Automated Update Schedule (PKT)

Pakistani wholesale markets update prices at different times of the day. The GitHub Action (`daily_update.yml`) runs automatically on the following schedule:

| Category | Pakistan Time (PKT) | UTC Cron | Reason |
| :--- | :--- | :--- | :--- |
| **Sabzi & Chicken** | `9:00 AM` | `0 4 * * *` | Market Committee lists release around 8:00–8:30 AM |
| **Sariya & Cement** | `11:30 AM` | `30 6 * * *` | Steel mills & dealers issue daily rates by 11:00 AM |
| **Manual Override** | Anytime | `workflow_dispatch` | Instant update for Petrol (15th/30th) or Car price changes |

---

## 🚀 Setup Instructions

### 1. GitHub Repository Settings
1. Go to **Settings > Actions > General**.
2. Scroll to **Workflow permissions**, select **Read and write permissions**, and click **Save**.
3. Go to **Settings > Secrets and variables > Actions** and click **New repository secret**:
   * **Name:** `GEMINI_API_KEY`
   * **Value:** Your free API key from [Google AI Studio](https://aistudio.google.com/).

### 2. Local Setup & Testing (Optional)
```bash
git clone https://github.com/AhsanRiaz9/dailypakrates.git
cd dailypakrates
pip install -r requirements.txt
export GEMINI_API_KEY="your_api_key_here"   # PowerShell: $env:GEMINI_API_KEY="your_api_key_here"
python update_rates.py                      # Or: python update_rates.py --category sabzi
```

### 3. Blogger Integration
1. Open your **Blogger Dashboard** and go to **Pages** (or **Posts**).
2. Create a new page (e.g., *Sariya Rate Today in Pakistan*).
3. Switch the editor from **Compose View** to **HTML View (`<>`)**.
4. Paste the corresponding code from `blogger/blogger_sariya.html` and replace `AhsanRiaz9`.
5. Add a short 2–3 line SEO description above the snippet and click **Publish**.

---

## 🛡️ Data Accuracy & Safety Rules
* **Zero-Overwrite Protection:** If a source website is temporarily down or returns empty/zero values, `update_rates.py` preserves the previous valid rates per section instead of breaking the live tables.
* **Outlier Filtering:** Both Gemini structured schema validation and hard PKR price bounds prevent formatting glitches from reaching `data/*.json`.

---

## 📄 License
This project is open-source and free to use for personal and commercial rate portals.
