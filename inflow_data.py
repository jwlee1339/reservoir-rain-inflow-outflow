# inflow_data.py
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

@dataclass
class InflowDataRecord:
    """Inflow Data Record"""
    st_no: str
    obs_datetime: datetime
    stage: float # stage in meters
    flow: float  # flow in cms
    discharge: float # discharge in cms

class InflowData:
    """Inflow Data"""
    def __init__(self):
        self.obs_flow: List[InflowDataRecord] = []
        self._obs_flow_map = {}

    def get_obs_flow(self, name: str, t: datetime) -> Optional[InflowDataRecord]:
        """取得 t 時刻觀測流量"""
        return self._obs_flow_map.get((name, t))

    def print_data(self):
        """Print Original data"""
        if not self.obs_flow:
            return
        
        sum_q = sum(r.flow for r in self.obs_flow)
        sum_d = sum(r.discharge for r in self.obs_flow)
        print(f"{'ST_NO':<6} {'DateTime':<19} {'STAGE':>8} {'INFLOW':>8} {'DISCHARGE':>10}")
        for record in self.obs_flow:
            print(f"{record.st_no:<6} {record.obs_datetime:%Y/%m/%d %H:%M} {record.stage:8.2f} {record.flow:8.2f} {record.discharge:10.2f}")
        
        print(f"{len(self.obs_flow)} Records, Inflow Sum = {sum_q:8.2f}, Discharge Sum = {sum_d:8.2f}")

    def retrieve_data(self, db_rows) -> int:
        """從 DB 查詢結果取出原始資料"""
        self.obs_flow.clear()
        self._obs_flow_map.clear()
        if not db_rows:
            return -1
        
        try:
            for row in db_rows:
                # 根據 get_reservoir_from_mssql.py 的查詢，欄位順序為:
                # Res_No(0), Date_Time(1), Stage(2), Inflow(3), Discharge(4)
                st_no = str(row[0])
                obs_datetime = row[1]
                
                try:
                    stage = float(row[2])
                    flow = float(row[3])
                    discharge = float(row[4])
                except (ValueError, TypeError):
                    stage = 0.0
                    flow = 0.0
                    discharge = 0.0
                
                record = InflowDataRecord(
                    st_no=st_no, obs_datetime=obs_datetime, stage=stage,
                    flow=flow, discharge=discharge,
                )
                self.obs_flow.append(record)
                self._obs_flow_map[(st_no, obs_datetime)] = record
        except (IndexError, Exception) as e:
            print(f"Error processing row: {row}. Error: {e}")
            return -1
            
        return len(self.obs_flow)

    def get_and_fill_data(self, names: List[str], obs_dates: List[datetime]) -> Optional[tuple[dict[str, dict[str, List[float]]], int]]:
        """
        根據給定的日期時間列表，為多個測站填入觀測流量，並回傳填補的資料點數量。
        此方法經過優化，只需遍歷一次日期列表即可處理所有測站。
        回傳結構: { "station_name": {"flow": [...], "stage": [...], "discharge": [...]}, ... }
        """
        if obs_dates is None:
            return None, 0
        
        # 為每個測站初始化一個包含 flow, stage, discharge 列表的字典
        results = {name: {'flow': [], 'stage': [], 'discharge': []} for name in names}
        fill_count = 0
        
        for dt in obs_dates:
            for name in names:
                record = self.get_obs_flow(name, dt)
                if record:
                    # 如果流量或放流量小於 0，視為缺漏值 (0.0)
                    flow_val = record.flow if record.flow >= 0 else -1.0
                    stage_val = record.stage if record.stage >= 0 else -1.0
                    discharge_val = record.discharge if record.discharge >= 0 else -1.0

                    results[name]['flow'].append(flow_val)
                    results[name]['stage'].append(stage_val)
                    results[name]['discharge'].append(discharge_val)
                else:
                    results[name]['flow'].append(-1.0)
                    results[name]['stage'].append(-1.0)
                    results[name]['discharge'].append(-1.0)
                    fill_count += 1
        return results, fill_count

    def add_inflows(self, q02: List[float], q04: List[float]) -> Optional[List[float]]:
        """Add LS02 and LS04 inflow"""
        if q02 is None or q04 is None:
            print("add_inflows(): No input data!")
            return None
        
        if len(q02) != len(q04):
            print("add_inflows(): data count not equal!")
            return None
            
        return [v1 + v2 for v1, v2 in zip(q02, q04)]

def interpolate_linear(data: List[float]) -> tuple[List[float], int]:
    """
    使用線性內插法填補列表中的缺漏值 (以 0.0 表示)。
    更新：現在以 -1.0 表示缺漏值。
    Args:
        data: 包含浮點數的列表，其中 0.0 被視為缺漏值。

    Returns:
        一個元組，包含:
        - 一個新的列表，其中的缺漏值已被內插填補。
        - 被內插填補的資料點數量。
    """
    if not data:
        return [], 0

    interpolated_data = list(data)
    i, fill_count = 0, 0
    while i < len(interpolated_data):
        # 找到一個缺漏值 (0.0)
        if interpolated_data[i] == -1.0:
            start_index = i - 1
            
            # 找到缺漏序列的結束點
            end_index = i
            while end_index < len(interpolated_data) and interpolated_data[end_index] == -1.0:
                end_index += 1

            # 取得前後的有效值
            prev_value = interpolated_data[start_index] if start_index >= 0 else None
            next_value = interpolated_data[end_index] if end_index < len(interpolated_data) else None

            # 如果前後都有有效值，則進行內插
            if prev_value is not None and next_value is not None:
                gap_len = end_index - start_index
                for j in range(start_index + 1, end_index):
                    step = j - start_index
                    interpolated_data[j] = prev_value + (next_value - prev_value) * step / gap_len
                    fill_count += 1
            i = end_index
        else:
            i += 1
    return interpolated_data, fill_count
