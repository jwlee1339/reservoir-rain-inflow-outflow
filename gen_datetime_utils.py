# gen_datetime_utils.py
from datetime import datetime, timedelta
from typing import List

def gen_obs_time_10min(start: datetime, end: datetime) -> List[datetime]:
    """
    產生日期及時間序列, 從 start 到 end, 間隔 10 分鐘
    """
    times = []
    current = start
    while current <= end:
        times.append(current)
        current += timedelta(minutes=10)
    return times

def gen_obs_time_hourly(start: datetime, end: datetime) -> List[datetime]:
    """
    產生日期及時間序列, 從 start 到 end, 間隔 60 分鐘
    """
    times = []
    current = start
    while current <= end:
        times.append(current)
        current += timedelta(minutes=60)
    return times
