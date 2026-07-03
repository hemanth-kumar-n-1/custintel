# CustIntel™ — Customer Intelligence Platform

> **Understand Customers. Drive Growth. Stay Ahead.**

A full-stack, enterprise-grade **RFM Customer Segmentation Platform** built with Python, Flask, Pandas, Plotly, and scikit-learn. Features an AI assistant (Aria), interactive charts, churn prediction, CLV forecasting, cohort analysis, and a beautiful dark/light UI.

---

## 🚀 Features

| Feature | Description |
|---|---|
| 📊 RFM Segmentation | Recency, Frequency, Monetary scoring with 5 segments |
| 💎 CLV Prediction | 1-year and 3-year Customer Lifetime Value estimates |
| 🚨 Churn Risk ML | Gradient Boosting churn probability (0–100%) per customer |
| 📅 Cohort Analysis | Monthly retention heatmap |
| 📉 Revenue Forecast | Linear regression 3-month projection |
| ⚖️ Pareto / 80-20 | Lorenz curve and Gini coefficient |
| 🔄 Migration Tracker | Sankey diagram of segment movement |
| 🌍 Geographic Analytics | Revenue by city (if city column present) |
| 🏷 Category Analytics | Revenue by product category |
| 🤖 Aria AI Assistant | Siri/Alexa-style chatbot — business + general knowledge |
| 📧 Campaign Planner | 30-day email schedule per segment |
| 🔮 What-If Simulator | R/F/M sliders → live segment prediction |
| 🛡 Data Quality Report | Cleaning stats, completeness, warnings |
| 🌙 Dark / Light Mode | Toggle between themes |
| 📤 CSV & HTML Export | Download segmented data and reports |
| 📁 Universal CSV Upload | Works with **any** transaction dataset |

---

## 🖥 Screenshots

Upload any CSV with Customer ID + Date + Amount columns — the platform handles the rest.

---

## ⚙️ Installation

```bash
# Clone the repo
git clone https://github.com/hemanth-kumar-n-1/custintel.git
cd custintel

# Install dependencies
pip install flask pandas numpy matplotlib seaborn plotly scikit-learn

# Run the app
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

---

## 📂 Project Structure

```
custintel/
├── app.py              # Flask backend — 20+ API routes
├── rfm_engine.py       # Core RFM engine (CLV, Churn, Cohort)
├── chat_engine.py      # Aria AI assistant
├── generate_data.py    # Synthetic dataset generator
├── static/
│   ├── app.js          # Frontend JS (charts, tables, interactions)
│   └── logo.svg        # CustIntel™ logo
└── templates/
    └── index.html      # Single-page application (SPA)
```

---

## 📋 Supported CSV Formats

Your CSV needs minimum 3 columns:
- **Customer ID** — any name (CustomerID, user_id, email, account_no…)
- **Transaction Date** — any parseable format
- **Transaction Amount** — currency symbols ($, £, ₹) auto-stripped

Works with: e-commerce orders, POS data, bank transactions, CRM exports, subscription data.

---

## 🤖 Aria AI Assistant

Ask Aria anything in natural language — even with typos:
- `"shw champ cust"` → Shows Champion customers
- `"wat is rfm"` → Full RFM explanation
- `"hw many at risk"` → Live At Risk count
- `"explain clv"` → CLV guide
- `"tell me a joke"` → 😄
- `"what should i do"` → Priority action plan

---

## 🛠 Tech Stack

- **Backend:** Python 3.10+, Flask
- **Analytics:** Pandas, NumPy, scikit-learn
- **Visualisation:** Plotly
- **Frontend:** Vanilla JS, CSS Variables (no framework)
- **AI:** Rule-based NLP engine (no external API)

---

## 👤 Author

**Hemanth Kumar N**  
[GitHub](https://github.com/hemanth-kumar-n-1)

---

*CustIntel™ — Built with ❤️ for data-driven decision making*
