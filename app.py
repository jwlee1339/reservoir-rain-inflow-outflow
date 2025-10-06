# app.py
import streamlit as st
from datetime import datetime, time
import pandas as pd
import os

from program import get_data, CATCHMENT_NAME
from plot_hydrograph import plot_hydrograph, find_top_rainfall_days

st.set_page_config(page_title="水庫歷線圖產生器", layout="wide")

st.title(f"'{CATCHMENT_NAME}' 降雨逕流歷線圖")

# --- Sidebar for User Inputs ---
st.sidebar.header("查詢條件")

# --- Date and Time Inputs ---
today = datetime.now()
d_start = st.sidebar.date_input("開始日期", today - pd.Timedelta(days=30))
t_start = st.sidebar.time_input("開始時間", time(0, 0))

d_end = st.sidebar.date_input("結束日期", today)
t_end = st.sidebar.time_input("結束時間", time(23, 0))

start_time = datetime.combine(d_start, t_start)
end_time = datetime.combine(d_end, t_end)

# --- Time Interval Input ---
interval_minutes = st.sidebar.selectbox(
    "時間間隔 (分鐘)",
    (60, 10),
    format_func=lambda x: f"{x} 分鐘"
)

# --- Action Button ---
if st.sidebar.button("1. 查詢並取得資料"):
    # --- Main Logic ---
    with st.spinner("正在從資料庫讀取資料..."):
        try:
            rain_df, flow_df, output_text, stats = get_data(start_time, end_time, interval_minutes)
            
            if rain_df.empty or flow_df.empty:
                st.warning("在指定的時間範圍內找不到資料。")
                st.stop()

            # Store data in session state
            st.session_state['rain_df'] = rain_df
            st.session_state['flow_df'] = flow_df
            st.session_state['output_text'] = output_text
            st.session_state['stats'] = stats
            st.session_state['data_loaded'] = True
            st.success("資料讀取與處理完成！")

        except Exception as e:
            st.error(f"處理資料時發生錯誤: {e}")
            st.stop()

if 'data_loaded' in st.session_state and st.session_state['data_loaded']:
    rain_df = st.session_state['rain_df']
    flow_df = st.session_state['flow_df']
    output_text = st.session_state['output_text']
    stats = st.session_state['stats']

    st.sidebar.markdown("---")
    st.sidebar.header("繪圖選項")

    # --- Plotting Options ---
    plot_option = st.sidebar.radio(
        "選擇繪圖事件",
        ("整個時間區段", "依據最大日雨量")
    )

    if st.sidebar.button("2. 產生圖表"):
        st.header("資料處理統計")
        
        rain_total = stats.get('rain_total', 0)
        rain_missing = stats.get('rain_missing', 0)
        flow_total = stats.get('flow_total', 0)
        flow_raw_missing = stats.get('flow_raw_missing', 0)
        flow_interpolated = stats.get('flow_interpolated', 0)

        st.info(
            f"""
            - **降雨資料**: 總共應有 {rain_total} 筆資料，其中 {rain_missing} 筆為缺漏值，已自動補 0。
            - **流量資料**: 總共應有 {flow_total} 筆資料，其中 {flow_raw_missing} 筆為原始缺漏值。
            - **資料內插**: 程式使用 **線性內插法** 補齊了 {flow_interpolated} 筆流量資料。
            """
        )

        st.header("資料預覽")
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("降雨資料")
            st.dataframe(rain_df.head())
        with col2:
            st.subheader("流量資料")
            st.dataframe(flow_df.head())

        st.header("歷線圖")

        if plot_option == "整個時間區段":
            with st.spinner("正在繪製完整區段圖表..."):
                fig = plot_hydrograph(rain_df, flow_df, event_date=rain_df.index[0])
                st.pyplot(fig)
        else:
            with st.spinner("正在尋找最大雨量日並繪圖..."):
                top_dates = find_top_rainfall_days(rain_df, top_n=3)
                if not top_dates:
                    st.warning("找不到有效的降雨事件。")
                else:
                    for i, event_date in enumerate(top_dates):
                        st.subheader(f"最大日雨量事件 Top {i+1}: {event_date.date()}")
                        
                        start_plot = event_date - pd.Timedelta(days=1)
                        base_end_time = event_date + pd.Timedelta(days=3)
                        recession_flow = flow_df[base_end_time:]
                        recession_end_time = recession_flow[recession_flow['inflow_cms'] < 10.0].first_valid_index()
                        end_plot = min(recession_end_time if pd.notna(recession_end_time) else base_end_time, flow_df.index[-1])
                        
                        rain_subset = rain_df[start_plot:end_plot]
                        flow_subset = flow_df[start_plot:end_plot]
                        
                        if not rain_subset.empty and not flow_subset.empty:
                            fig = plot_hydrograph(rain_subset, flow_subset, event_date)
                            st.pyplot(fig)
                        else:
                            st.warning(f"事件 {event_date.date()} 的資料不足，無法繪圖。")
        
        st.download_button(
            label="下載資料文字檔 (.txt)",
            data=output_text,
            file_name=f"{start_time:%Y%m%d}_{end_time:%Y%m%d}_rain_inflow.txt",
            mime="text/plain"
        )