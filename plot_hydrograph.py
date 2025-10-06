# plot_hydrograph.py
# 2025-10-07
# 解析降雨逕流資料檔案並繪製歷線圖

import matplotlib.pyplot as plt
import pandas as pd
from typing import List, Tuple
import matplotlib.figure

# 集水區面積 (平方公里)
CATCHMENT_AREA_KM2 = 303.0
# 集水區名稱
CATCHMENT_NAME = "翡翠水庫集水區"
# 大壩高度 (公尺)
DAM_HEIGHT_M = 122.5
# 大壩壩頂高程 (公尺)
DAM_ELEVATION_M = 172.5

# --- 設定中文字體 ---
# 確保 matplotlib 可以正確顯示中文
# Windows 使用 'Microsoft JhengHei' (微軟正黑體)
# macOS 可使用 'Arial Unicode MS'
plt.rcParams['font.sans-serif'] = ['Microsoft JhengHei'] 
plt.rcParams['axes.unicode_minus'] = False  # 解決負號顯示問題

def plot_hydrograph(rain_df: pd.DataFrame, flow_df: pd.DataFrame, event_date: pd.Timestamp) -> matplotlib.figure.Figure:
    """繪製降雨逕流歷線圖"""
    fig, ax1 = plt.subplots(figsize=(15, 6))
    fig.subplots_adjust(right=0.80) # 為第三個Y軸騰出空間

    # --- 計算並標註洪峰流量和總雨量 ---
    # 找出洪峰流量及其時間
    peak_flow = flow_df['inflow_cms'].max()
    peak_flow_time = flow_df['inflow_cms'].idxmax()

    # 計算事件當日的總雨量
    daily_rain_total = rain_df[rain_df.index.date == event_date.date()]['rainfall_mm'].sum()
    max_hourly_rain = rain_df['rainfall_mm'].max()

    # --- 計算降雨體積、流量體積與逕流係數 ---
    # 動態計算時間間隔 (秒)
    if len(flow_df.index) > 1:
        time_delta = (flow_df.index[1] - flow_df.index[0]).total_seconds()
    else:
        time_delta = 3600 # 若只有一筆資料，預設為 1 小時
    # 列印時間間隔 (秒)
    print(f"時間間隔 (秒): {time_delta}")

    interval_minutes = int(time_delta / 60)

    # 1. 降雨體積 (立方公尺) = 總雨量(公尺) * 集水區面積(平方公尺)
    total_event_rain_mm = rain_df['rainfall_mm'].sum() * time_delta / 3600.0
    rainfall_volume_m3 = (total_event_rain_mm / 1000.0) * (CATCHMENT_AREA_KM2 * 1e6)

    # 2. 流量體積 (立方公尺) = 流量(立方公尺/秒) * 時間(秒) 的總和
    runoff_volume_m3 = flow_df['inflow_cms'].sum() * time_delta

    # 3. 放流體積 (立方公尺)
    discharge_volume_m3 = flow_df['discharge_cms'].sum() * time_delta

    # 4. 逕流係數
    runoff_coefficient = (runoff_volume_m3 / rainfall_volume_m3) if rainfall_volume_m3 > 0 else 0

    # --- 繪製入流量歷線 (主要 Y 軸) ---
    p1, = ax1.plot(flow_df.index, flow_df['inflow_cms'], color='b', label='觀測入流量 (cms)')
    p2, = ax1.plot(flow_df.index, flow_df['discharge_cms'], color='c', linestyle='--', label='觀測放流量 (cms)')
    ax1.set_xlabel('日期時間', fontsize=12)
    ax1.set_ylabel('流量 (cms)', color='b', fontsize=12)
    ax1.tick_params(axis='y', labelcolor='b')
    ax1.grid(True, which='both', linestyle='--', linewidth=0.5)

    # --- 設定Y軸範圍 (最大值的1.67倍) ---
    ax1.set_ylim(0, peak_flow * 1.67 if peak_flow > 0 else 10)

    # --- 繪製降雨柱狀圖 (次要 Y 軸) ---
    ax2 = ax1.twinx()
    ax2.spines['right'].set_position(('axes', 1.0)) # 原始次要Y軸保持在右側
    # 動態計算柱狀圖寬度 (單位: 天)，並保留 15% 的間隙
    # time_delta 是秒，一天有 24 * 3600 秒
    bar_width_in_days = time_delta / (24 * 3600)
    bar_width = bar_width_in_days * 0.85
    p3 = ax2.bar(rain_df.index, rain_df['rainfall_mm'], width=bar_width, color='green', alpha=0.7, label='降雨量 (mm)')
    ax2.set_ylabel('降雨量 (mm)', color='green', fontsize=12)
    ax2.tick_params(axis='y', labelcolor='green')
    ax2.invert_yaxis() # 反轉Y軸
    
    # --- 繪製水位歷線 (第三個 Y 軸) ---
    ax3 = ax1.twinx()
    # 將第三個Y軸移到圖表右側更遠處
    ax3.spines['right'].set_position(('axes', 1.12))
    p4, = ax3.plot(flow_df.index, flow_df['stage_m'], color='purple', linestyle=':', label='水位 (m)')
    ax3.set_ylabel('水位 (m)', color='purple', fontsize=12)
    ax3.tick_params(axis='y', labelcolor='purple')
    # 設定水位Y軸的範圍
    ax3.set_ylim(DAM_ELEVATION_M - DAM_HEIGHT_M, DAM_ELEVATION_M)

    # 設定降雨Y軸的範圍 (最大值的4倍)
    ax2.set_ylim((max_hourly_rain * 4) if max_hourly_rain > 0 else 10, 0)

    # --- 標註洪峰流量 ---
    if not flow_df.empty and peak_flow > 0:
        # 在洪峰位置繪製一個紅色的空心圓
        ax1.plot(peak_flow_time, peak_flow, 'o', markersize=10, markerfacecolor='none', markeredgecolor='red', markeredgewidth=1.5)
        # 在圓點上方標註文字
        ax1.annotate(f'洪峰流量: {peak_flow:.2f} cms\n@ {peak_flow_time:%m/%d %H:%M}',
                     xy=(peak_flow_time, peak_flow),
                     xytext=(peak_flow_time, peak_flow + ax1.get_ylim()[1] * 0.05), # 向上偏移5%的Y軸範圍
                     fontsize=10, color='red', ha='center', va='bottom')

    # --- 設定圖表格式 ---
    title_text = f'{event_date.date()} {CATCHMENT_NAME}降雨逕流歷線圖 (時間間隔: {interval_minutes} 分鐘)'
    fig.suptitle(title_text, fontsize=16, fontweight='bold')
    # 合併所有圖例，並將其放置在右上角
    plots = [p1, p2, p3, p4]
    labels = [p.get_label() for p in plots]
    ax1.legend(plots, labels, loc='upper right', bbox_to_anchor=(1, 0.9))
    info_text = (
        f"逕流係數: {runoff_coefficient:.3f}\n"
        f"逕流體積: {runoff_volume_m3 / 1e6:.2f} 百萬 m³\n"
        f"放流體積: {discharge_volume_m3 / 1e6:.2f} 百萬 m³\n"
        f"降雨體積: {rainfall_volume_m3 / 1e6:.2f} 百萬 m³\n"
        f"事件總雨量: {total_event_rain_mm:.2f} mm"
    )
    # 將文字框放置在右上角，圖例的下方
    ax1.text(0.98, 0.58, info_text, transform=ax1.transAxes, fontsize=12,
             horizontalalignment='right', verticalalignment='top',
             bbox=dict(boxstyle='round,pad=0.5', fc='yellow', alpha=0.5))
    # plt.savefig(output_filename, dpi=300)
    # plt.show()
    return fig

def find_top_rainfall_days(rain_df: pd.DataFrame, top_n: int = 3) -> List[pd.Timestamp]:
    """找出日雨量最大的前 N 天"""
    daily_rain = rain_df['rainfall_mm'].resample('D').sum()
    top_days = daily_rain.nlargest(top_n)
    return top_days.index.tolist()
