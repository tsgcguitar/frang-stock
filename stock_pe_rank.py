import streamlit as st
import yfinance as yf
import pandas as pd

# --- 設定頁面 ---
st.set_page_config(page_title="美股 Forward P/E 實時排行", layout="wide")

# --- 自定義函數：產生評價邏輯 (模仿老李風格) ---
def get_evaluation(pe, symbol):
    if pe is None:
        return "數據缺失/虧損"
    
    if symbol == "TSLA" or pe > 80:
        return "🏎️ 信仰股/高成長溢價 (無法用常理估值)"
    elif pe < 25:
        return "🟢 估值具吸引力 (買入/加倉區)"
    elif 25 <= pe < 30:
        return "🟡 估值合理 (中性觀望)"
    elif 30 <= pe < 40:
        return "🟠 估值偏高 (考慮減倉)"
    else:
        return "🔴 估值過熱 (昂貴)"

# --- 側邊欄：設定股票清單 ---
st.sidebar.header("⚙️ 設定")
default_stocks = "NVDA, AAPL, MSFT, GOOGL, AMZN, META, TSLA, TSM"
user_input = st.sidebar.text_area("輸入股票代號 (用逗號分隔)", value=default_stocks, height=100)

# 將輸入字串轉為清單
tickers = [t.strip().upper() for t in user_input.split(",") if t.strip()]

st.title("📊 美股 Forward P/E (前瞻本益比) 實時排行")
st.markdown("數據來源：Yahoo Finance | 點擊表頭可排序 | 點擊連結查看K線圖")

if st.button("🔄 立即更新數據"):
    st.rerun()

# --- 抓取數據主邏輯 ---
data_list = []
progress_text = "正在抓取即時數據，請稍候..."
my_bar = st.progress(0, text=progress_text)

for i, symbol in enumerate(tickers):
    try:
        stock = yf.Ticker(symbol)
        info = stock.info
        
        # 抓取關鍵數據
        fwd_pe = info.get('forwardPE', None)
        name = info.get('shortName', symbol)
        current_price = info.get('currentPrice', 0)
        
        # 產生 Yahoo Finance 圖表連結
        chart_url = f"https://finance.yahoo.com/quote/{symbol}"
        
        # 評價邏輯
        comment = get_evaluation(fwd_pe, symbol)

        data_list.append({
            "代號": symbol,
            "公司名稱": name,
            "現價 ($)": current_price,
            "Forward P/E": round(fwd_pe, 2) if fwd_pe else 9999, # 若無數據設為極大值以便排序
            "Forward P/E (顯示)": round(fwd_pe, 2) if fwd_pe else None,
            "評價與邏輯": comment,
            "K線圖": chart_url
        })
    except Exception as e:
        st.error(f"無法抓取 {symbol}: {e}")
    
    # 更新進度條
    my_bar.progress((i + 1) / len(tickers), text=progress_text)

my_bar.empty() # 清除進度條

# --- 處理數據並顯示 ---
if data_list:
    df = pd.DataFrame(data_list)
    
    # 預設依照 Forward P/E 由小到大排序
    df = df.sort_values(by="Forward P/E", ascending=True)
    
    # 重新加入排名索引
    df.reset_index(drop=True, inplace=True)
    df.index += 1 # 讓排名從 1 開始
    df.index.name = "排名"

    # 顯示表格 (使用 st.dataframe 支援連結功能)
    st.dataframe(
        df[[ "公司名稱", "代號", "現價 ($)", "Forward P/E (顯示)", "評價與邏輯", "K線圖"]],
        column_config={
            "K線圖": st.column_config.LinkColumn(
                "走勢圖",
                help="點擊前往 Yahoo Finance 查看線圖",
                display_text="📈 查看線圖"
            ),
            "Forward P/E (顯示)": st.column_config.NumberColumn(
                "Forward P/E (預估)",
                format="%.2fx"
            ),
            "現價 ($)": st.column_config.NumberColumn(
                format="$%.2f"
            )
        },
        use_container_width=True,
        height=400
    )
    
    # 顯示簡單的柱狀圖比較
    st.subheader("📉 估值比較圖 (越低越便宜)")
    # 過濾掉極端值 (例如虧損或 P/E 過高) 以免圖表壞掉
    chart_df = df[df["Forward P/E"] < 200].copy()
    st.bar_chart(chart_df, x="代號", y="Forward P/E (顯示)", color="#4CAF50")

else:
    st.warning("沒有找到任何股票數據，請檢查代號是否正確。")

st.markdown("---")
st.caption("註：Forward P/E 採用 Yahoo Finance 分析師平均預估數據，可能會隨股價即時變動。")
