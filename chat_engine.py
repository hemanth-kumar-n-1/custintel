# =============================================================================
# chat_engine.py — CustIntel™ Aria AI — Maximum Intelligence Edition
# =============================================================================
import random, re
from datetime import datetime
import pandas as pd

_history = []

_FIX = {
    "recncy":"recency","recensy":"recency","rcency":"recency","recencey":"recency",
    "frequncy":"frequency","frequecy":"frequency","frquency":"frequency",
    "monetry":"monetary","monatry":"monetary","monitary":"monetary",
    "champ ":"champion ","champs":"champions","champoin":"champion","chmpion":"champion",
    "loyl ":"loyal ","loyel":"loyal","lyal":"loyal",
    "potntial":"potential","potntl":"potential","potentail":"potential",
    "atrisk":"at risk","at-risk":"at risk","atrik":"at risk",
    "lst cust":"lost customers","lst ":"lost ","shw ":"show ","wat ":"what ",
    "hw ":"how ","whi ":"why ","analize":"analyze","analze":"analyze",
    "recomend":"recommend","campain":"campaign","campgn":"campaign",
    "custmer":"customer","custmr":"customer","cust ":"customer ",
    "revnue":"revenue","rev ":"revenue ","chrn":"churn","churnn":"churn",
    "seg ":"segment ","segmnt":"segment","insght":"insight","kpis":"kpis",
    "dtset":"dataset","ds ":"dataset ","retentin":"retention","cohrt":"cohort",
    "forcast":"forecast","purchse":"purchase","ltv":"clv",
}

def _fix(t):
    for w,r in _FIX.items():
        t = re.sub(r'\b'+re.escape(w.strip())+r'\b', r.strip(), t)
    return t

def _has(t, *kws): return any(k in t for k in kws)
def _pick(*o): return random.choice(o)
def _fmt(n):
    try:
        n=float(n)
        if n>=1e6: return f"${n/1e6:.2f}M"
        if n>=1e3: return f"${n/1e3:.1f}k"
        return f"${n:,.2f}"
    except: return str(n)
def _pct(a,b):
    try: return f"{round(float(a)/float(b)*100,1)}%" if float(b) else "0%"
    except: return "0%"

def _snap(rfm):
    if rfm is None: return {}
    try:
        vc=rfm["Segment"].value_counts(); t=len(rfm); tr=float(rfm["Monetary"].sum())
        sr=rfm.groupby("Segment")["Monetary"].sum()
        sa=rfm.groupby("Segment")["Monetary"].mean()
        return {"total":t,"revenue":tr,
            "champions":int(vc.get("Champions",0)),"loyal":int(vc.get("Loyal Customers",0)),
            "potential":int(vc.get("Potential Loyalists",0)),"at_risk":int(vc.get("At Risk",0)),
            "lost":int(vc.get("Lost Customers",0)),
            "avg_rfm":round(float(rfm["RFM_Total"].mean()),1),
            "avg_recency":round(float(rfm["Recency"].mean()),1),
            "avg_frequency":round(float(rfm["Frequency"].mean()),1),
            "avg_monetary":round(float(rfm["Monetary"].mean()),2),
            "avg_clv":round(float(rfm["CLV_1Y"].mean()),2) if "CLV_1Y" in rfm.columns else 0,
            "avg_clv3":round(float(rfm["CLV_3Y"].mean()),2) if "CLV_3Y" in rfm.columns else 0,
            "high_churn":int((rfm["ChurnRisk"]>=60).sum()) if "ChurnRisk" in rfm.columns else 0,
            "med_churn":int(((rfm["ChurnRisk"]>=30)&(rfm["ChurnRisk"]<60)).sum()) if "ChurnRisk" in rfm.columns else 0,
            "avg_churn":round(float(rfm["ChurnRisk"].mean()),1) if "ChurnRisk" in rfm.columns else 0,
            "champ_rev":float(sr.get("Champions",0)),"loyal_rev":float(sr.get("Loyal Customers",0)),
            "atrisk_rev":float(sr.get("At Risk",0)),"lost_rev":float(sr.get("Lost Customers",0)),
            "pot_rev":float(sr.get("Potential Loyalists",0)),
            "champ_avg":float(sa.get("Champions",0)),"loyal_avg":float(sa.get("Loyal Customers",0)),
            "atrisk_avg":float(sa.get("At Risk",0)),
            "top5":rfm.nlargest(5,"Monetary")[["CustomerID","Segment","Monetary","R_Score","F_Score","M_Score"]].to_dict(orient="records"),
            "max_recency":int(rfm["Recency"].max()),"min_recency":int(rfm["Recency"].min()),
            "max_monetary":float(rfm["Monetary"].max()),
        }
    except: return {}

JOKES=[
    "Why did the data scientist break up with the database? Too many NULL relationships. 😄",
    "Why do programmers prefer dark mode? Because light attracts bugs! 🐛",
    "An SQL query walks into a bar and asks two tables: 'Can I join you?' 😄",
    "Why was the spreadsheet stressed? Too many pivot points in life. 😅",
    "I told my dataset a joke. It didn't respond. Silent feature. 🤫",
    "What do you call a Python that doesn't move? A staticmethod. 🐍",
    "Why did the function cry? Nobody ever called it. 😢",
    "A Champion customer walks into a bar — RFM score 555, drinks on the house! 🏆",
    "How many data scientists does it take to change a light bulb? It depends on the sample size. 💡",
    "What did the ML model say to the data? 'You complete me.' 🤖",
    "Why did the analyst go to therapy? Too many unresolved joins. 😂",
    "I have a joke about big data... but it's too large to load. 📊",
]
FACTS=[
    "Amazon processes 1.6M+ orders daily — using real-time RFM scoring to power every recommendation.",
    "Netflix saves $1 billion/year using ML churn prediction. Their retention team tracks cohorts daily.",
    "Acquiring a new customer costs 5–7× more than retaining an existing one — that's why RFM matters.",
    "Companies using advanced segmentation report up to 760% higher revenue from email campaigns.",
    "The Pareto Principle (80/20) was discovered by Vilfredo Pareto in 1896 studying land ownership.",
    "Starbucks' loyalty programme generates 40%+ of US revenue — pure RFM in action.",
    "Amazon's recommendation engine drives 35% of their total revenue through personalisation.",
    "The average e-commerce business loses 20–30% of customers annually through natural churn.",
    "SQL was invented at IBM in the 1970s by Donald Chamberlin and Raymond Boyce.",
    "The first computer 'bug' was a real moth found inside the Harvard Mark II in 1947 by Grace Hopper.",
    "Python is named after Monty Python's Flying Circus — not the snake. 🐍",
    "Data is the new oil — but unlike oil, data doesn't run out when you use it.",
]
MOTIV=[
    "You've got this! 💪 Every data problem is just a puzzle waiting to be solved.",
    "The best analysts aren't those who know everything — they're the ones who ask the right questions.",
    "Hard days are part of every analyst's journey. The important thing is you showed up today.",
    "Break it into small steps: one query, one chart, one insight at a time. You'll get there! 🚀",
    "Your data doesn't lie. Trust the numbers, question the assumptions, and keep going.",
    "Rome wasn't built in a day, and neither was a great analytics dashboard. Keep at it! 📊",
    "Every expert was once a beginner. You're already ahead by asking questions.",
]

def _respond(raw, t, s):
    # ── GREETINGS ─────────────────────────────────────────────────────────────
    if _has(t,"hello","hi ","hi!","hey ","hey!","howdy","hiya","good morning","good afternoon","good evening","morning","evening","what's up","whats up","wassup","greetings","namaste","sup ","yo ,"):
        h=datetime.now().hour; tg="Good morning" if h<12 else "Good afternoon" if h<17 else "Good evening"
        return _pick(
            f"{tg}! I'm **Aria**, CustIntel's AI assistant. 😊 Ask me anything — customer analytics, business strategy, coding, general knowledge, or just a chat. What's on your mind?",
            f"Hey! 👋 I'm **Aria**. I can help with your data, explain business insights, write SQL, answer coding questions, tell jokes, or just have a conversation. What would you like to explore?",
            f"{tg}! Welcome to CustIntel™. I'm Aria — your analytics AI, business consultant, and friendly companion all in one. What can I help you with?",
        )

    # ── HOW ARE YOU ───────────────────────────────────────────────────────────
    if _has(t,"how are you","how r u","you okay","you good","hows it going","u ok","feeling okay","you alright"):
        return _pick(
            "Doing great, thank you! 😊 Always ready to dive into data or have a good conversation. What are we working on today?",
            "Running at full capacity! 🚀 Ready to help with analytics, strategy, coding, or anything else. What do you need?",
            "Fantastic! I love a good analytics challenge. What's on your mind?",
        )

    # ── IDENTITY ──────────────────────────────────────────────────────────────
    if _has(t,"who are you","your name","what are you","introduce yourself","what can you do","capabilities","how can you help","what do you know"):
        return ("I'm **Aria** — CustIntel™'s AI Assistant, Enterprise Edition. 🤖\n\n"
                "I'm your all-in-one expert:\n"
                "• 📊 **Data Analyst** — interpret metrics, find patterns, explain charts\n"
                "• 💼 **Business Consultant** — translate data into strategy and revenue impact\n"
                "• 🔬 **Data Scientist** — explain ML, RFM, CLV, churn prediction, forecasting\n"
                "• 📣 **Marketing Strategist** — campaigns, win-back, loyalty programmes\n"
                "• 💻 **Coding Expert** — Python, pandas, SQL, machine learning\n"
                "• 🧠 **General Knowledge** — science, history, facts, any explanation\n"
                "• 😄 **Friendly Companion** — jokes, motivation, casual chat\n\n"
                "I understand typos and abbreviations. Just ask naturally!\n"
                "Try: `shw champ cust` · `wat is rfm` · `hw many at risk` · `explain clv` · `tell me a joke`")

    # ── THANKS ────────────────────────────────────────────────────────────────
    if _has(t,"thank","thanks","cheers","appreciate","great job","well done","you're great","amazing","brilliant","awesome","you're the best","love you","perfect","excellent","wonderful","superb"):
        return _pick(
            "You're very welcome! 😊 That's what I'm here for. What would you like to explore next?",
            "Glad I could help! 💙 Feel free to ask me anything else.",
            "Thank you! 🙏 Great working with you. What's next?",
            "Anytime! 😊 Keep the questions coming!",
        )

    # ── BYE ───────────────────────────────────────────────────────────────────
    if _has(t,"bye","goodbye","see you","later","take care","good night","farewell","cya","ttyl","gotta go","signing off"):
        return _pick(
            "Take care! 👋 Come back whenever you need insights — your data will be here waiting.",
            "Goodbye! 🚀 Remember: data-driven decisions always beat gut instinct. See you soon!",
            "Bye! Great session. Good luck with your campaigns! 💙",
        )

    # ── JOKES ─────────────────────────────────────────────────────────────────
    if _has(t,"joke","funny","make me laugh","humor","humour","tell me something funny","pun","comedy","laugh"):
        return "😄 Here's one:\n\n**" + random.choice(JOKES) + "**\n\nWant another? Just ask!"

    # ── FACTS ─────────────────────────────────────────────────────────────────
    if _has(t,"fun fact","did you know","random fact","tell me something","surprise me","interesting fact","trivia"):
        return "**💡 Fun Fact:**\n\n" + random.choice(FACTS) + "\n\nWant another? Just ask!"

    # ── MOTIVATION ────────────────────────────────────────────────────────────
    if _has(t,"motivat","inspire","encourage","stressed","feeling down","hard day","tired","demotivat","exhausted","struggle","give up","cant do","hopeless","sad","frustrated","worried"):
        return random.choice(MOTIV) + "\n\nIs there something specific I can help you work through? 😊"

    # ── COMPLIMENTS ───────────────────────────────────────────────────────────
    if _has(t,"you're smart","you're intelligent","you're helpful","best ai","best assistant","better than chatgpt","better than siri","better than alexa","you're amazing"):
        return _pick(
            "Aw, that means a lot! 😊 I'm built specifically for customer analytics, so I try to be as useful as possible.",
            "You're too kind! 💙 I just love helping people make better business decisions. What's next?",
            "Thank you! 🚀 Now let's do something great with your data!",
        )

    # ── MATH ─────────────────────────────────────────────────────────────────
    mx = re.search(r'[\d\s\+\-\*\/\(\)\^\.%]+', raw)
    if mx and any(op in t for op in ["+","-","*","/","^","calculate","compute","equal","times","divide","percent","squared"]):
        try:
            expr=mx.group(0).strip().replace("^","**").replace("×","*").replace("÷","/")
            if len(expr)>1 and any(c.isdigit() for c in expr) and any(op in expr for op in ["+","-","*","/","**"]):
                res=eval(expr,{"__builtins__":{}})
                return f"**{expr.strip()} = {res}** 🧮\n\nNeed me to apply this to your customer data? I can calculate revenue per segment, CLV, campaign ROI, or anything else."
        except: pass

    # ── DATE / TIME ───────────────────────────────────────────────────────────
    if _has(t,"what time","current time","today's date","what day","what date","what year","what month","todays date"):
        now=datetime.now()
        return (f"⏰ **{now.strftime('%A, %B %d, %Y')}** at **{now.strftime('%I:%M %p')}**\n\n"
                "On a business note — timing is critical in analytics. Win-back campaigns sent within 7 days of inactivity recover 3× more customers than those sent after 30 days.")

    # ── WEATHER ───────────────────────────────────────────────────────────────
    if _has(t,"weather","temperature","rain","sunny","cloudy","hot outside","cold outside","forecast today"):
        return "I don't have live weather data, but your phone or weather.com can help! 🌤\n\nWhat I *can* forecast is your **revenue** — check the **Revenue Forecast** panel for a 3-month projection based on your transaction trends! 📈"

    # ── PYTHON / CODING ───────────────────────────────────────────────────────
    if _has(t,"pandas","dataframe","groupby","read_csv","to_csv","merge","pivot","qcut","resample"):
        return ("**Pandas — RFM Calculation** 🐼\n\n"
                "```python\nimport pandas as pd\n\ndf = pd.read_csv('orders.csv')\ndf['order_date'] = pd.to_datetime(df['order_date'])\ntoday = pd.Timestamp.now()\n\nrfm = df.groupby('customer_id').agg(\n    Recency   = ('order_date',  lambda x: (today - x.max()).days),\n    Frequency = ('order_id',   'nunique'),\n    Monetary  = ('amount',     'sum')\n).reset_index()\n\n# Score 1-5\nrfm['R'] = pd.qcut(rfm['Recency'],   5, labels=[5,4,3,2,1], duplicates='drop').astype(int)\nrfm['F'] = pd.qcut(rfm['Frequency'].rank(method='first'), 5, labels=[1,2,3,4,5]).astype(int)\nrfm['M'] = pd.qcut(rfm['Monetary'].rank(method='first'),  5, labels=[1,2,3,4,5]).astype(int)\nrfm['RFM_Total'] = rfm['R'] + rfm['F'] + rfm['M']\n```\n\n"
                "**Key pandas operations for analytics:**\n"
                "• `groupby().agg()` — aggregate per customer\n"
                "• `pd.qcut()` — split into equal-frequency bins (quintiles)\n"
                "• `merge()` — join DataFrames like SQL JOIN\n"
                "• `pivot_table()` — cross-tabulation and cohort tables\n"
                "• `resample()` — time-series aggregation (monthly revenue)\n\n"
                "Want me to explain any specific pandas operation?")

    if _has(t,"sql","select ","from ","where ","group by","order by","join ","subquery","window function","ntile","cte","with "):
        return ("**SQL RFM Query** 🗄️\n\n"
                "```sql\nWITH rfm_base AS (\n    SELECT customer_id,\n        DATEDIFF(CURDATE(), MAX(order_date)) AS recency,\n        COUNT(DISTINCT order_id)             AS frequency,\n        SUM(order_value)                     AS monetary\n    FROM orders\n    GROUP BY customer_id\n),\nscored AS (\n    SELECT *,\n        NTILE(5) OVER (ORDER BY recency DESC)  AS r_score,\n        NTILE(5) OVER (ORDER BY frequency)     AS f_score,\n        NTILE(5) OVER (ORDER BY monetary)      AS m_score\n    FROM rfm_base\n)\nSELECT *, r_score+f_score+m_score AS rfm_total,\n    CASE\n        WHEN r_score+f_score+m_score >= 13 THEN 'Champions'\n        WHEN r_score+f_score+m_score >= 10 THEN 'Loyal Customers'\n        WHEN r_score+f_score+m_score >= 7  THEN 'Potential Loyalists'\n        WHEN r_score+f_score+m_score >= 4  THEN 'At Risk'\n        ELSE 'Lost Customers'\n    END AS segment\nFROM scored;\n```\n\n"
                "Uses **CTEs** and **Window Functions (NTILE)** — the most powerful SQL features for analytics.\n\nWant me to explain any part of this?")

    if _has(t,"machine learning","sklearn","scikit","gradient boosting","random forest","neural network","deep learning","classification","regression","clustering","xgboost","model train","predict"):
        return ("**ML Models in CustIntel™** 🤖\n\n"
                "**1. Churn Prediction (Gradient Boosting)**\n"
                "```python\nfrom sklearn.ensemble import GradientBoostingClassifier\nfrom sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler\n\npipe = Pipeline([\n    ('scaler', StandardScaler()),\n    ('model', GradientBoostingClassifier(n_estimators=80, max_depth=3))\n])\nX = rfm[['R_Score','F_Score','M_Score','Recency','Frequency','Monetary']].values\ny = (rfm['R_Score'] <= 2).astype(int)  # 1 = likely churned\npipe.fit(X, y)\nchurn_prob = pipe.predict_proba(X)[:,1] * 100  # 0-100%\n```\n\n"
                "**2. Revenue Forecasting (Linear Regression)**\n"
                "```python\nfrom sklearn.linear_model import LinearRegression\nimport numpy as np\n\nmonthly = df.groupby('month')['amount'].sum().values\nX = np.arange(len(monthly)).reshape(-1,1)\nmodel = LinearRegression().fit(X, monthly)\nnext_months = model.predict([[len(X)],[len(X)+1],[len(X)+2]])\n```\n\n"
                "Want a deeper explanation of any ML concept?")

    if _has(t,"python","coding","programming","code","def ","class ","import ","function","loop","list","dictionary","numpy","matplotlib","seaborn","plotly"):
        return ("I love talking code! 💻\n\nI can explain or write:\n"
                "• **pandas** — DataFrames, groupby, merge, qcut, pivot, resample\n"
                "• **SQL** — SELECT, JOIN, GROUP BY, NTILE, CTEs, Window Functions\n"
                "• **scikit-learn** — classification, regression, clustering, pipelines\n"
                "• **Python basics** — functions, classes, list comprehensions, decorators\n"
                "• **Matplotlib/Plotly** — charts, dashboards, visualisations\n"
                "• **NumPy** — arrays, broadcasting, mathematical operations\n\n"
                "What specific topic or code would you like me to help with?")

    # ── RFM EXPLANATION ───────────────────────────────────────────────────────
    if _has(t,"what is rfm","explain rfm","rfm mean","rfm stand","rfm work","rfm score","rfm model","rfm framework","rfm concept","about rfm","rfm methodology","describe rfm"):
        avg=s.get("avg_rfm","N/A")
        return (f"**RFM Analysis — Complete Guide** 📊\n\n"
                "RFM is the gold standard customer segmentation framework used by Amazon, Netflix, Starbucks, and thousands of e-commerce brands.\n\n"
                "**R — Recency** ⏱️\nHow recently did the customer purchase?\n• Score 5 = purchased in the last few days\n• Score 1 = hasn't purchased in months\n• Recent buyers respond 3–5× better to campaigns\n\n"
                "**F — Frequency** 🔄\nHow many orders placed?\n• Score 5 = most frequent buyer\n• Score 1 = bought only once\n• Frequent buyers have higher loyalty and lower churn risk\n\n"
                "**M — Monetary** 💰\nHow much total revenue generated?\n• Score 5 = highest spenders\n• Score 1 = lowest spenders\n• Identifies financially most valuable customers\n\n"
                "**Scoring:** Each dimension split into 5 quintiles (1–5). Total = R+F+M (range 3–15)\n\n"
                "**Segments:**\n• 13–15 → 🏆 Champions\n• 10–12 → ⭐ Loyal Customers\n• 7–9 → 🌱 Potential Loyalists\n• 4–6 → ⚠️ At Risk\n• 3 → 💔 Lost Customers\n\n"
                + (f"**Your current avg RFM score: {avg}/15**" if avg!="N/A" else "Load your dataset to see live scores!"))

    # ── CLV ───────────────────────────────────────────────────────────────────
    if _has(t,"clv","ltv","lifetime value","customer lifetime","customer value","worth","predict value","future revenue","expected revenue"):
        avg1=s.get("avg_clv",0); avg3=s.get("avg_clv3",0)
        return ("**Customer Lifetime Value (CLV)** 💎\n\n"
                "CLV = total revenue expected from a customer throughout their relationship.\n\n"
                "**Formula:** `CLV = Avg Order Value × Purchases/Year × Expected Lifespan`\n\n"
                "**Why it matters:**\n• Justifies acquisition and retention spend\n• Business rule: CLV ≥ 3× Customer Acquisition Cost\n• Moving a customer up ONE segment can double their CLV\n\n"
                "**CLV by segment pattern:**\n• Champions → ~5× average CLV\n• Loyal → ~2–3× average\n• Potential → ~1× average\n• At Risk → declining, ~0.5× average\n• Lost → near zero\n\n"
                + (f"**Your data:** Avg 1-Year CLV: **{_fmt(avg1)}** | Avg 3-Year CLV: **{_fmt(avg3)}**\n→ Check the **CLV panel** for segment breakdown." if avg1 else "Load your dataset to calculate live CLV!"))

    # ── CHURN ─────────────────────────────────────────────────────────────────
    if _has(t,"churn","churning","churn risk","losing customer","customer leaving","retention","prevent churn","reduce churn","churn rate","attrition"):
        h=s.get("high_churn",0); avg=s.get("avg_churn",0); med=s.get("med_churn",0)
        resp=("**Churn Risk Analysis** 🚨\n\n"
              "**What is churn?** A customer stops purchasing from your business.\n\n"
              "**How predicted here:** Gradient Boosting ML model trained on R,F,M scores + raw metrics → 0–100% churn probability.\n\n"
              "**Risk levels:**\n• 🔴 High (>60%) — Immediate action\n• 🟡 Medium (30–60%) — Monitor and nurture\n• 🟢 Low (<30%) — Maintain engagement\n\n"
              "**Prevention by risk:**\n• High: Personal outreach + 20% discount + urgency message\n• Medium: Personalised email + product recommendations\n• Low: Regular loyalty engagement, points reminders\n\n"
              "**Business impact:** Retaining a customer costs 5–7× less than acquiring one.\n\n")
        if h>0: resp+=f"**Your data:** {h} customers >60% churn risk | {med} medium risk | Avg risk: {avg}%\n→ Check the **Churn Risk** panel for the full list."
        else: resp+="Load your dataset to see live churn predictions!"
        return resp

    # ── COHORT ────────────────────────────────────────────────────────────────
    if _has(t,"cohort","cohort analysis","retention rate","monthly retention","how to read cohort","interpret cohort","retention matrix","cohort heatmap"):
        return ("**Cohort Retention Analysis** 📅\n\n"
                "**What is a cohort?** A group of customers who made their FIRST purchase in the same month.\n\n"
                "**How to read the matrix:**\n• Each row = a cohort (e.g. Jan 2023 new customers)\n• Each column = Month 0, 1, 2... after first purchase\n• Each cell = % of original cohort still buying\n• Month 0 is always 100%\n\n"
                "**Healthy benchmarks for e-commerce:**\n• Month 1 retention > 25% = Good\n• Month 3 retention > 15% = Healthy\n• Improving over time = Your strategy is working\n\n"
                "**Red flags:**\n• Steep drop Month 0→1 = Poor first experience/onboarding\n• Flat decline = No reason to return (loyalty problem)\n• One outstanding cohort = Find what you did differently!\n\n"
                "→ Check the **Cohort** panel to see your live retention heatmap.")

    # ── PARETO / 80-20 ────────────────────────────────────────────────────────
    if _has(t,"pareto","80/20","80 20","lorenz","gini","revenue concentration","top 20","top 10 percent"):
        return ("**Pareto Analysis (80/20 Rule)** ⚖️\n\n"
                "**The Pareto Principle:** ~80% of revenue comes from ~20% of customers.\n\n"
                "**Gini Coefficient:** Measures revenue inequality (0 = perfectly equal, 1 = one customer has all revenue). Typical e-commerce: 0.6–0.8.\n\n"
                "**Business implications:**\n• High concentration = Your top customers matter enormously — losing even a few impacts revenue significantly\n• Low concentration = More resilient base — no single-customer dependency risk\n\n"
                "**Action based on Pareto:**\n• Identify your top 20% → These are your Champions and top Loyal Customers\n• Prioritise retention spend on these customers → Highest ROI\n• Build programmes to move the 'next 20%' up\n\n"
                "→ Check the **Pareto** panel to see your Lorenz curve and exact 80/20 breakdown.")

    # ── CHAMPIONS ─────────────────────────────────────────────────────────────
    if s and _has(t,"champion","best customer","top customer","vip","shw champ","show champ","who are champion","champion segment"):
        n=s["champions"]; rev=s["champ_rev"]; tr=s["revenue"]; total=s["total"]; avg=s["champ_avg"]
        return (f"**Champions Analysis** 🏆\n\n"
                f"Highest RFM score (13–15). Purchased recently, buy often, spend the most.\n\n"
                f"**Your numbers:**\n• Count: **{n}** customers ({_pct(n,total)} of base)\n"
                f"• Revenue: **{_fmt(rev)}** ({_pct(rev,tr)} of total)\n"
                f"• Avg spend: **{_fmt(avg)}** per Champion\n\n"
                f"**Strategy:**\n• 🎖️ VIP loyalty programme with exclusive benefits\n"
                f"• 🚀 Early access to new products and sales\n"
                f"• ⭐ Referral programme — they love your brand\n"
                f"• 💌 Personalised thank-you messages and milestone rewards\n"
                f"• 🎁 Surprise delights (unexpected upgrades, personalised notes)\n\n"
                f"**Expected result:** Proper Champion nurturing increases CLV by 20–35% and generates high-quality referrals at near-zero cost.")

    # ── AT RISK ───────────────────────────────────────────────────────────────
    if s and _has(t,"at risk","atrisk","at-risk","going quiet","win back","win-back","winback","re-engage","inactive customer"):
        n=s["at_risk"]; rev=s["atrisk_rev"]; total=s["total"]; avg=s["atrisk_avg"]
        urg="🚨 **URGENT**" if n>total*0.2 else "⚠️ **Attention needed**"
        return (f"**At Risk Analysis** ⚠️\n\n"
                f"Were good customers, now going quiet. Low Recency despite decent history. RFM Total: 4–6.\n\n"
                f"{urg}\n• Count: **{n}** ({_pct(n,total)} of base)\n"
                f"• Revenue at risk: **{_fmt(rev)}** ({_pct(rev,s['revenue'])} of total)\n"
                f"• Avg historical spend: **{_fmt(avg)}**\n\n"
                f"**Act NOW** — without action in 7–14 days, they become Lost (recovery drops from 30% → 5%).\n\n"
                f"**Win-Back Campaign:**\n• Day 1: 'We miss you' + 15% discount\n• Day 7: Urgency reminder\n• Day 14: Survey — 'What would bring you back?'\n• Day 21: Final 20% offer\n• Day 30: Move to Lost if no response\n\n"
                f"**Expected recovery:** ~15–30% = approximately **{_fmt(rev*0.22)}** recovered.")

    # ── LOYAL ─────────────────────────────────────────────────────────────────
    if s and _has(t,"loyal customer","loyal cust","loyal segment","who are loyal","show loyal"):
        n=s["loyal"]; rev=s["loyal_rev"]; total=s["total"]; avg=s["loyal_avg"]
        return (f"**Loyal Customers Analysis** ⭐\n\n"
                f"Consistent buyers with good frequency and spend. RFM Total: 10–12.\n\n"
                f"**Your numbers:** {n} customers ({_pct(n,total)}) | Revenue: {_fmt(rev)} ({_pct(rev,s['revenue'])})\n\n"
                f"**Strategy:**\n• 🏆 Tiered loyalty points/cashback programme\n• 👥 Referral programme ('Give $10, Get $10')\n• 💌 Personalised milestone emails (X months with us)\n• 🎯 Upsell to premium products via purchase history\n• 🔔 First-to-know for restocks and new products\n\n"
                f"**Goal:** Convert 20–30% of Loyal Customers to Champions within 90 days.")

    # ── POTENTIAL LOYALISTS ───────────────────────────────────────────────────
    if s and _has(t,"potential loyalist","potential loyal","potential cust","potential segment","promising","show potential"):
        n=s["potential"]; total=s["total"]; rev=s["pot_rev"]
        return (f"**Potential Loyalists Analysis** 🌱\n\n"
                f"Buy occasionally, decent spend — haven't committed yet. RFM Total: 7–9. Your #1 growth opportunity.\n\n"
                f"**Your numbers:** {n} customers ({_pct(n,total)}) | Revenue: {_fmt(rev)} ({_pct(rev,s['revenue'])})\n\n"
                f"**Nurture Strategy:**\n• 📧 'You might also like' personalised recommendations\n• 💰 10% off next purchase (7-day expiry drives urgency)\n• 🔄 Cross-sell: 'Complete your collection'\n• ⭐ 'Friends & Family' early access invitation\n\n"
                f"**Expected result:** Converting 25% to Loyal Customers adds significant recurring revenue.")

    # ── LOST ─────────────────────────────────────────────────────────────────
    if s and _has(t,"lost customer","lost cust","inactive customer","lost segment","lapsed","dormant","show lost"):
        n=s["lost"]; rev=s["lost_rev"]; total=s["total"]
        return (f"**Lost Customers Analysis** 💔\n\n"
                f"Haven't purchased in a very long time. RFM Total: 3. Recovery rate < 5%.\n\n"
                f"**Your numbers:** {n} customers ({_pct(n,total)}) | Historical revenue: {_fmt(rev)}\n\n"
                f"**Reactivation (one shot):**\n• ONE final email: 'It's been a while — 25% off, no conditions'\n• Subject: 'We haven't forgotten you ❤️'\n• Showcase best-reviewed products\n• No response in 14 days → suppress from all lists\n\n"
                f"**Important:** Suppressing unresponsive contacts actually **improves deliverability** for your active campaigns. Keeping them hurts your sender reputation score.")

    # ── SEGMENT OVERVIEW ─────────────────────────────────────────────────────
    if s and _has(t,"segment","distribution","breakdown","all segment","overview","how many customer","segmentation","show all","shw seg","customer breakdown"):
        t2=s["total"]; tr=s["revenue"]
        health = "✅ Strong base" if s["champions"]+s["loyal"]>t2*0.3 else "⚠️ Focus on retention"
        return (f"**Customer Segmentation — Full Breakdown** 📊\n\n"
                f"**Total: {t2:,} customers | Revenue: {_fmt(tr)}**\n\n"
                f"| Segment | Count | Share | Revenue | Avg Spend |\n|---|---|---|---|---|\n"
                f"| 🏆 Champions | {s['champions']} | {_pct(s['champions'],t2)} | {_pct(s['champ_rev'],tr)} | {_fmt(s['champ_avg'])} |\n"
                f"| ⭐ Loyal | {s['loyal']} | {_pct(s['loyal'],t2)} | {_pct(s['loyal_rev'],tr)} | {_fmt(s['loyal_avg'])} |\n"
                f"| 🌱 Potential | {s['potential']} | {_pct(s['potential'],t2)} | {_pct(s['pot_rev'],tr)} | — |\n"
                f"| ⚠️ At Risk | {s['at_risk']} | {_pct(s['at_risk'],t2)} | {_pct(s['atrisk_rev'],tr)} | {_fmt(s['atrisk_avg'])} |\n"
                f"| 💔 Lost | {s['lost']} | {_pct(s['lost'],t2)} | {_pct(s['lost_rev'],tr)} | — |\n\n"
                f"**Health check:** {health}\n\nAsk me about any specific segment for deep analysis!")

    # ── REVENUE ───────────────────────────────────────────────────────────────
    if s and _has(t,"revenue","how much money","total earn","total sales","total income","how much did","show revenue","revenue analysis","shw rev","sales figure","earning"):
        tr=s["revenue"]; t2=s["total"]
        return (f"**Revenue Analysis** 💰\n\n**Total Revenue: {_fmt(tr)}**\n\n"
                f"**By segment:**\n• 🏆 Champions: {_fmt(s['champ_rev'])} ({_pct(s['champ_rev'],tr)})\n"
                f"• ⭐ Loyal: {_fmt(s['loyal_rev'])} ({_pct(s['loyal_rev'],tr)})\n"
                f"• 🌱 Potential: {_fmt(s['pot_rev'])} ({_pct(s['pot_rev'],tr)})\n"
                f"• ⚠️ At Risk: {_fmt(s['atrisk_rev'])} ({_pct(s['atrisk_rev'],tr)} — recoverable)\n"
                f"• 💔 Lost: {_fmt(s['lost_rev'])} ({_pct(s['lost_rev'],tr)})\n\n"
                f"**Insight:** {'⚠️ Revenue heavily concentrated in Champions — protect them with VIP programmes immediately.' if s['champions']<t2*0.15 else '✅ Revenue reasonably distributed across segments.'}\n\n"
                f"→ Check **Revenue Forecast** panel for a 3-month projection and **Pareto** panel for the 80/20 breakdown.")

    # ── TOP CUSTOMERS ─────────────────────────────────────────────────────────
    if s and _has(t,"top customer","best customer","highest spend","most valuable","biggest customer","who spend most","shw top","show top","richest customer"):
        tops=s.get("top5",[])
        if not tops: return "Load your dataset to see your top customers!"
        lines="\n".join([f"  {i+1}. **{r['CustomerID']}** | {r['Segment']} | Spend: {_fmt(r['Monetary'])} | R:{r['R_Score']} F:{r['F_Score']} M:{r['M_Score']}" for i,r in enumerate(tops)])
        return (f"**Top 5 Customers by Total Spend** 👑\n\n{lines}\n\n"
                "**Tip:** These customers deserve personalised attention beyond automated campaigns. "
                "A personal message from your team increases loyalty dramatically.\n\n"
                "→ Click any row in the **Customer Table** for their full 360° profile!")

    # ── KPIs ─────────────────────────────────────────────────────────────────
    if s and _has(t,"kpi","metric","key indicator","dashboard metric","performance","business health","how is my business","overall performance","explain metric"):
        return (f"**Your Business KPIs** 📈\n\n"
                f"• 👥 Total Customers: **{s['total']:,}**\n"
                f"• 💰 Total Revenue: **{_fmt(s['revenue'])}**\n"
                f"• 📊 Avg RFM Score: **{s['avg_rfm']}/15** {'🟢' if s['avg_rfm']>=9 else '🟡' if s['avg_rfm']>=7 else '🔴'}\n"
                f"• ⏱️ Avg Recency: **{s['avg_recency']} days** {'🟢' if s['avg_recency']<60 else '🟡' if s['avg_recency']<120 else '🔴'}\n"
                f"• 🔄 Avg Frequency: **{s['avg_frequency']} orders**\n"
                f"• 💵 Avg Order Value: **{_fmt(s['avg_monetary'])}**\n"
                f"• 💎 Avg CLV (1Y): **{_fmt(s['avg_clv'])}**\n"
                f"• 🔥 High Churn Risk: **{s['high_churn']} customers** {'🔴 Act now!' if s['high_churn']>s['total']*0.15 else '🟡 Monitor' if s['high_churn']>0 else '🟢 Low risk'}\n\n"
                + ("⚠️ Multiple risk signals — focus on win-back campaigns and churn prevention now." if s['avg_recency']>120 or s['high_churn']>s['total']*0.15
                   else "✅ Key metrics look healthy. Focus on upgrading Potential Loyalists and protecting Champions."))

    # ── STRATEGY ──────────────────────────────────────────────────────────────
    if s and _has(t,"what should i do","strategy","recommend","suggest","advice","next step","action plan","priorit","help me","how to improve","wat to do","give me a plan","what now"):
        a=[]
        if s["at_risk"]:   a.append(f"**1. 🚨 Win-back {s['at_risk']} At Risk** — {_fmt(s['atrisk_rev'])} at stake → Launch 7-day email campaign. Highest immediate ROI.")
        if s["champions"]: a.append(f"**2. 🏆 Protect {s['champions']} Champions** — {_pct(s['champ_rev'],s['revenue'])} of revenue → VIP programme + early access.")
        if s["potential"]: a.append(f"**3. 🌱 Upgrade {s['potential']} Potential Loyalists** → 10% discount email, 7-day expiry.")
        if s["high_churn"]: a.append(f"**4. 🚨 Intervene on {s['high_churn']} high churn-risk customers** → Personal outreach before they lapse.")
        if s["lost"]:      a.append(f"**5. 💔 Final push for {s['lost']} Lost Customers** → One email, 25% off, then suppress.")
        return ("**Your Priority Action Plan** 🎯\n\n" + "\n\n".join(a) +
                "\n\n**Rule:** Retention costs 5–7× less than acquisition. Always prioritise keeping existing customers.\n\n"
                "→ Go to the **Recommendations** panel for full details with revenue impact estimates.")

    # ── CAMPAIGN ──────────────────────────────────────────────────────────────
    if s and _has(t,"campaign","email campaign","email strategy","marketing","promotion","discount","what to send","email idea","email subject","send email","campain"):
        return (f"**Campaign Strategy by Segment** 📧\n\n"
                f"**🏆 Champions ({s['champions']})**\nSubject: 'You're our #1 — exclusive VIP benefits 🎖️'\nOffer: Early access + referral reward\n\n"
                f"**⭐ Loyal ({s['loyal']})**\nSubject: 'Your loyalty points are waiting 💫'\nOffer: Points multiplier + tier unlock\n\n"
                f"**🌱 Potential ({s['potential']})**\nSubject: '10% off expires in 7 days ⏰'\nOffer: Personalised recommendations + discount\n\n"
                f"**⚠️ At Risk ({s['at_risk']})**\nSubject: 'We miss you — 15% off, no minimum 🙏'\nOffer: Win-back discount + survey\n\n"
                f"**💔 Lost ({s['lost']})**\nSubject: 'One last chance — 25% off ❤️'\nOffer: Maximum incentive, single send, then suppress\n\n"
                f"→ See the **Campaign Plan** panel for the full 30-day schedule!")

    # ── MARKETING KNOWLEDGE ───────────────────────────────────────────────────
    if _has(t,"marketing","digital marketing","customer acquisition","growth","a/b test","funnel","conversion","lead","brand","advertising","cpc","ctr","roas","roi","acquisition cost","cac"):
        return ("**Marketing Analytics for Customer Retention** 📣\n\n"
                "**Key metrics:**\n• **CAC** (Customer Acquisition Cost) = Total Spend ÷ New Customers\n"
                "• **LTV:CAC Ratio** → Healthy = ≥ 3:1\n• **ROAS** = Revenue ÷ Ad Spend\n"
                "• **CTR** = Clicks ÷ Impressions\n• **Conversion Rate** = Purchases ÷ Visitors\n\n"
                "**RFM-based marketing framework:**\n"
                "• Champions → Referral programs (near-zero cost, high reward)\n"
                "• Loyal → Loyalty/upsell campaigns\n"
                "• Potential → First-repeat-purchase nudge\n"
                "• At Risk → Win-back automation (trigger after X days of inactivity)\n"
                "• Lost → Single reactivation blast, then suppress\n\n"
                "**A/B testing tip:** Subject line testing alone varies open rates by 200–400%.\n\n"
                + (f"**Your data:** {s['at_risk']} At Risk customers representing {_fmt(s['atrisk_rev'])} in recoverable revenue — start there for highest ROI." if s else "Load your data to see personalised campaign recommendations!"))

    # ── DATA QUALITY ──────────────────────────────────────────────────────────
    if _has(t,"data quality","missing value","duplicate","clean data","null","nan","outlier","data issue","data problem","data cleaning","preprocessing"):
        return ("**Data Quality in Analytics** 🛡️\n\n"
                "**Why it matters:** Garbage in = garbage out. Poor quality → wrong segments → wasted campaigns.\n\n"
                "**Common issues and auto-fixes in this platform:**\n"
                "• **Missing values** → rows with null customer/date/amount removed automatically\n"
                "• **Duplicates** → exact duplicate rows dropped\n"
                "• **Negative amounts** → returns/refunds removed from RFM calculation\n"
                "• **Currency symbols** → $, £, ₹, € stripped automatically from amount columns\n"
                "• **Date formats** → any parseable format auto-detected and converted\n"
                "• **Encoding** → UTF-8 and Latin-1 both handled automatically\n\n"
                "**Impact of poor data:**\n"
                "• Wrong segment assignment → wrong campaign → wasted budget\n"
                "• Inflated frequency → overstating loyalty\n"
                "• Missing transactions → understating CLV\n\n"
                "→ Check the **Data Quality** panel for your dataset's full cleaning report.")

    # ── STATISTICS ────────────────────────────────────────────────────────────
    if _has(t,"statistic","mean","median","mode","standard deviation","variance","correlation","regression","p-value","hypothesis","normal distribution","bell curve","outlier detection","z-score"):
        return ("**Statistics for Data Analysis** 📐\n\n"
                "**Descriptive Statistics:**\n• **Mean** = average (sensitive to outliers)\n"
                "• **Median** = middle value (better for skewed data like order values)\n"
                "• **Mode** = most frequent value\n"
                "• **Std Dev** = spread around the mean\n\n"
                "**In RFM context:**\n• High recency std dev = very mixed customer behaviour\n"
                "• Low std dev = predictable, consistent customer base\n"
                "• Monetary is usually right-skewed (log-normal) — a few high spenders pull the mean up\n\n"
                "**Inferential Statistics:**\n• **Correlation** (-1 to +1) — how two variables move together\n"
                "• **P-value** < 0.05 = statistically significant result\n"
                "• **Regression** = predict one variable from others\n\n"
                "Want me to explain how to interpret any specific statistic in your customer data?")

    # ── AI / ML GENERAL ───────────────────────────────────────────────────────
    if _has(t,"what is ai","what is artificial intelligence","what is machine learning","what is deep learning","explain ai","explain ml","neural network","nlp","natural language"):
        return ("**Artificial Intelligence (AI) Explained** 🤖\n\n"
                "AI = simulation of human intelligence in machines.\n\n"
                "**Key branches:**\n• **Machine Learning** — learns from data (used here for churn prediction)\n"
                "• **Deep Learning** — neural networks with many layers (powers ChatGPT, image AI)\n"
                "• **NLP** — understanding human language (how I understand your questions!)\n"
                "• **Computer Vision** — interpreting images/video\n\n"
                "**In CustIntel™:**\n• Gradient Boosting → Churn probability (0–100%)\n"
                "• Linear Regression → Revenue forecasting (3-month projection)\n"
                "• Quintile scoring (qcut) → RFM segment assignment\n\n"
                "**Why ML beats rules-based systems:** ML finds hidden patterns in data that humans would never spot manually. "
                "Our churn model considers 7 features simultaneously to predict each customer's risk.\n\n"
                "Want a deeper explanation of any AI/ML concept?")

    # ── NO DATA LOADED ────────────────────────────────────────────────────────
    if not s and _has(t,"champion","at risk","revenue","customer","segment","churn","clv","rfm","lost","loyal","potential","data","analysis","analyz","show","how many","kpi","metric","top","breakdown"):
        return ("I'd love to answer that with real numbers! But no dataset is loaded yet. 📂\n\n"
                "**Get started in 30 seconds:**\n"
                "1. Click **Load Data** in the left sidebar\n"
                "2. Click **▶ Run Sample** for instant demo data, OR\n"
                "3. Upload your own CSV file\n\n"
                "**Minimum CSV requirements:**\n"
                "• Customer identifier (any column name)\n"
                "• Transaction date (any parseable format)\n"
                "• Transaction amount (currency symbols stripped automatically)\n\n"
                "Works with: e-commerce orders, POS data, bank transactions, subscriptions, CRM exports — any transaction dataset.")

    # ── GENERAL FALLBACK ──────────────────────────────────────────────────────
    return _pick(
        "That's an interesting topic! Could you give me a bit more context?\n\nI can help with:\n• 📊 Customer analytics and RFM insights\n• 💼 Business strategy and marketing\n• 💻 Python, SQL, and data science\n• 🧠 General knowledge and explanations\n• 😄 Jokes, facts, and casual conversation\n\nJust ask naturally — even with typos! 😊",
        "I want to give you the best possible answer. Could you elaborate a bit? I understand typos and abbreviations — feel free to ask in your own words!",
        "Hmm, let me make sure I understand correctly. Could you rephrase or add a bit more detail? I'm here to help with anything! 😊",
    )


# ─── MAIN PUBLIC FUNCTION ────────────────────────────────────────────────────
def chat(message: str, rfm=None) -> dict:
    global _history
    original = message.strip()
    if not original:
        return {"reply": "I didn't catch that — could you say it again? 😊", "data": None, "typing_delay": 400}

    t = _fix(original.lower())
    s = _snap(rfm)

    _history.append({"role":"user","content":original})
    if len(_history) > 30:
        _history = _history[-30:]

    try:
        reply = _respond(original, t, s)
    except Exception as ex:
        reply = f"I ran into an unexpected issue. Please try again! (Error: {ex})"

    _history.append({"role":"assistant","content":reply})
    delay = min(1800, 400 + len(reply) * 2)
    return {"reply": reply, "data": None, "typing_delay": delay}


def clear_history():
    global _history
    _history = []
