import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import date
from pathlib import Path

st.set_page_config(page_title="Options Trading Lab", page_icon="📈", layout="wide")
DATA = Path(__file__).parent / "data"
JOURNAL = DATA / "journal.csv"
DATA.mkdir(exist_ok=True)

def market_data():
    rng=np.random.default_rng(7); rows=[]
    for t in ["SPY","QQQ","IWM","DIA","AAPL","MSFT","NVDA","AMZN","META","TSLA"]:
        p=float(rng.uniform(100,650))
        for i in range(60):
            p*=1+rng.normal(0,.004)
            rows.append({"Ticker":t,"Date":pd.Timestamp("2026-09-01")+pd.Timedelta(days=i),
                         "Close":p})
    return pd.DataFrame(rows)

def setups():
    rng=np.random.default_rng(11); rows=[]
    for t in ["SPY","QQQ","IWM","DIA","AAPL","MSFT","NVDA","AMZN","META","TSLA"]:
        iv=float(rng.uniform(.18,.58)); trend=float(rng.normal(0,.8))
        for dte in [0,1,2,3,5,7]:
            for s in ["CCS","PCS","CDS","PDS"]:
                prob=float(np.clip(.52+trend*.04+(0.04 if dte else 0)+rng.normal(0,.025),.35,.88))
                width=float(rng.choice([1,2,3,5,10]))
                if s in ["CCS","PCS"]:
                    credit=max(.05,width*(.10+iv*.12)*prob); profit=credit*100; loss=max((width-credit)*100,1)
                else:
                    debit=max(.05,width*(.08+iv*.10)*(1-prob)); profit=max((width-debit)*100,1); loss=debit*100
                rr=profit/loss; liq=float(np.clip(rng.normal(.88,.07),.55,.99))
                tech=float(np.clip(.55+trend*.12+rng.normal(0,.06),.2,.92))
                ev=prob*profit-(1-prob)*loss
                score=float(np.clip(20*prob+15*np.clip(ev/(loss+1),0,1)+15*np.clip(rr/(rr+1),0,1)+10*liq+10*.82+10*np.clip(iv/.55,0,1)+10*tech+5*.75+5*.82,0,100))
                rows.append({"Ticker":t,"Strategy":s,"DTE":dte,"Probability":prob*100,"IV":iv*100,
                             "Max Profit":profit,"Max Loss":loss,"R:R":rr,"EV":ev,
                             "Liquidity":liq*100,"Technical":tech*100,"Score":score})
    return pd.DataFrame(rows)

def journal():
    cols=["date","ticker","strategy","dte","entry","exit","contracts","max_profit","max_loss","pnl","notes"]
    if JOURNAL.exists():
        d=pd.read_csv(JOURNAL)
        for c in cols:
            if c not in d.columns: d[c]=""
        return d[cols]
    return pd.DataFrame(columns=cols)

st.title("📈 OPTIONS TRADING LAB")
st.caption("Research + paper-trading dashboard • demo data until a verified market-data provider is connected")

with st.sidebar:
    st.header("Control Center")
    account=st.number_input("Paper account ($)",100.0,1000000.0,5000.0,100.0)
    risk=st.slider("Max risk / trade",.1,2.0,.5,.1)
    max_contracts=st.number_input("Max contracts",1,10,1)
    st.metric("Risk budget",f"${account*risk/100:,.2f}")
    st.divider(); st.write("**Data status**")
    st.success("Demo market engine online")
    st.warning("Live data not connected")

m=market_data(); s=setups(); ranked=s.sort_values("Score",ascending=False)
c=st.columns(5)
c[0].metric("Market","OPEN*"); c[1].metric("SPY",f"${m[m.Ticker=='SPY'].Close.iloc[-1]:.2f}","+0.42%")
c[2].metric("QQQ",f"${m[m.Ticker=='QQQ'].Close.iloc[-1]:.2f}","+0.31%")
c[3].metric("Top Score",f"{ranked.Score.iloc[0]:.1f}/100"); c[4].metric("Risk Budget",f"${account*risk/100:.2f}")

tabs=st.tabs(["🏠 Dashboard","📊 Market Chart","🔎 Scanner","🛡 Conservative","⚖️ Balanced","🚀 Aggressive","📝 Trade Journal","📅 P/L Calendar","📈 Performance","🧪 Backtest","⚙️ Data / Settings"])

with tabs[0]:
    st.subheader("Market overview")
    fig=go.Figure()
    for t in ["SPY","QQQ","IWM"]:
        d=m[m.Ticker==t].copy(); d["Indexed"]=d.Close/d.Close.iloc[0]*100
        fig.add_trace(go.Scatter(x=d.Date,y=d.Indexed,mode="lines",name=t))
    fig.update_layout(height=420,title="Normalized market movement — illustrative demo data",yaxis_title="Indexed price")
    st.plotly_chart(fig,use_container_width=True)
    st.subheader("Top 10 balanced setups")
    q=ranked.head(10).copy(); q.insert(0,"Rank",range(1,11))
    st.dataframe(q,use_container_width=True,hide_index=True)

with tabs[1]:
    st.subheader("Interactive price chart")
    t=st.selectbox("Underlying",sorted(m.Ticker.unique()))
    d=m[m.Ticker==t]
    fig=go.Figure(go.Scatter(x=d.Date,y=d.Close,mode="lines",name=t))
    fig.update_layout(height=520,title=f"{t} price chart — demo historical series",xaxis_title="Date",yaxis_title="Price")
    st.plotly_chart(fig,use_container_width=True)
    st.info("When connected to real data, this becomes the actual underlying chart used by the scanner.")

with tabs[2]:
    st.subheader("🔎 Master scanner")
    a,b,c=st.columns(3)
    ds=a.multiselect("DTE",[0,1,2,3,5,7],[0,1,2,3,5,7])
    ss=b.multiselect("Strategy",["CCS","PCS","CDS","PDS"],["CCS","PCS","CDS","PDS"])
    ts=c.multiselect("Ticker",sorted(s.Ticker.unique()),sorted(s.Ticker.unique()))
    f=s[s.DTE.isin(ds)&s.Strategy.isin(ss)&s.Ticker.isin(ts)].sort_values("Score",ascending=False).copy()
    f.insert(0,"Rank",range(1,len(f)+1))
    st.dataframe(f.head(25),use_container_width=True,hide_index=True)
    if len(f):
        p=f.iloc[0]; x=np.linspace(-2,2,250)
        if p.Strategy in ["CCS","PCS"]: y=np.where(abs(x)<.5,.60,.60-(abs(x)-.5))
        else: y=np.where(abs(x)<.5,-.60+abs(x),-.60)
        pf=go.Figure(go.Scatter(x=x,y=y*100,mode="lines",name="Expiration P/L"))
        pf.add_hline(y=0,line_dash="dash")
        pf.update_layout(height=350,title=f"{p.Ticker} {p.Strategy} illustrative payoff",xaxis_title="Underlying move ($)",yaxis_title="P/L / contract ($)")
        st.plotly_chart(pf,use_container_width=True)

for i,(name,title,cond) in enumerate([
    ("Conservative","🛡 Conservative",(s.Probability>=72)&(s["Max Loss"]<=250)),
    ("Balanced","⚖️ Balanced",np.ones(len(s),dtype=bool)),
    ("Aggressive","🚀 Aggressive",s["R:R"]>=1.2)]):
    with tabs[3+i]:
        st.subheader(title)
        f=s[cond].sort_values("Score",ascending=False).head(10).copy()
        f.insert(0,"Rank",range(1,len(f)+1))
        st.dataframe(f,use_container_width=True,hide_index=True)
        st.caption("Demo research classifications only; not live trading instructions.")

with tabs[6]:
    st.subheader("📝 Paper-trade journal")
    j=journal()
    with st.form("trade"):
        c=st.columns(6)
        d=c[0].date_input("Date",date.today()); ticker=c[1].text_input("Ticker","SPY")
        strategy=c[2].selectbox("Strategy",["CCS","PCS","CDS","PDS","Iron Condor","Calendar","Diagonal","Long Call","Long Put"])
        dte=c[3].number_input("DTE",0,365,0); contracts=c[4].number_input("Contracts",1,10,1); pnl=c[5].number_input("P/L ($)",0.0,step=1.0)
        c2=st.columns(4); entry=c2[0].number_input("Entry",0.0); exitp=c2[1].number_input("Exit",0.0)
        mp=c2[2].number_input("Max profit",0.0); ml=c2[3].number_input("Max loss",0.0); notes=st.text_area("Notes")
        ok=st.form_submit_button("Add paper trade")
    if ok:
        row=pd.DataFrame([{"date":str(d),"ticker":ticker.upper(),"strategy":strategy,"dte":dte,"entry":entry,"exit":exitp,"contracts":contracts,"max_profit":mp,"max_loss":ml,"pnl":pnl,"notes":notes}])
        pd.concat([j,row],ignore_index=True).to_csv(JOURNAL,index=False); st.success("Saved.")
    st.dataframe(journal(),use_container_width=True,hide_index=True)

with tabs[7]:
    st.subheader("📅 Daily P/L")
    j=journal()
    if len(j):
        j["pnl"]=pd.to_numeric(j.pnl,errors="coerce").fillna(0); daily=j.groupby("date",as_index=False).pnl.sum()
        fig=go.Figure(go.Bar(x=daily.date,y=daily.pnl,name="Daily P/L"))
        fig.update_layout(height=380,title="Daily paper-trading P/L",yaxis_title="P/L ($)")
        st.plotly_chart(fig,use_container_width=True); st.dataframe(daily.sort_values("date",ascending=False),use_container_width=True,hide_index=True)
    else: st.info("Your calendar will populate after paper trades are logged.")

with tabs[8]:
    st.subheader("📈 Performance")
    j=journal()
    if len(j):
        j["pnl"]=pd.to_numeric(j.pnl,errors="coerce").fillna(0); wins=(j.pnl>0).sum(); losses=(j.pnl<0).sum()
        c=st.columns(4); c[0].metric("Total P/L",f"${j.pnl.sum():,.2f}"); c[1].metric("Win rate",f"{wins/len(j)*100:.1f}%")
        c[2].metric("Avg winner",f"${j.loc[j.pnl>0,'pnl'].mean() if wins else 0:,.2f}"); c[3].metric("Avg loser",f"${j.loc[j.pnl<0,'pnl'].mean() if losses else 0:,.2f}")
        st.bar_chart(j.groupby("strategy").pnl.sum())
    else: st.info("No journal data yet.")

with tabs[9]:
    st.subheader("🧪 Backtest")
    st.warning("Connect verified point-in-time option data before trusting any performance result.")
    st.markdown("Historical underlying → historical option chain → strategy reconstruction → entry/exit rules → slippage → P/L → drawdown → scanner calibration.")

with tabs[10]:
    st.subheader("⚙️ Data / Settings")
    st.markdown("**Data layer:** real-time quotes, historical bars, historical option quotes/trades, Greeks, IV, volume/open interest, corporate actions, market calendar, slippage and costs.\n\n**Provider connector:** designed to accept a legitimate API/MCP without rewriting the dashboard.\n\n**Execution:** paper-trading only in this build.")
