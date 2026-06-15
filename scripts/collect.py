#!/usr/bin/env python3
"""A股云端数据采集脚本 - GitHub Actions 每日自动运行"""
import akshare as ak
import pandas as pd
import json, os, sys
from datetime import datetime, timedelta

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
TRACKER = os.path.join(DATA_DIR, "tracker.csv")
DAILY = os.path.join(DATA_DIR, "daily.json")

# ---- 配置 ----
SYMBOLS = {
    "002057": "中钢天源",
    "600986": "浙文互联",
    "600644": "乐山电力",
    "000001": "上证指数",
}
TRACKED_CODES = ["002057", "600095", "603323"]  # 活跃推荐跟踪

def fetch_quotes():
    """获取行情数据"""
    today = datetime.now().strftime("%Y%m%d")
    try:
        df = ak.stock_zh_a_spot_em()
        return df
    except Exception as e:
        print(f"AkShare获取失败: {e}")
        return None

def update_tracker(df_spot):
    """更新 tracker.csv"""
    today = datetime.now().strftime("%Y-%m-%d")
    results = []
    
    if df_spot is None:
        print("无行情数据，跳过更新")
        return
    
    for code in TRACKED_CODES:
        row = df_spot[df_spot["代码"].str.contains(code.replace("sh","").replace("sz",""))]
        if not row.empty:
            r = row.iloc[0]
            results.append({
                "date": today,
                "code": code,
                "name": r.get("名称", "?"),
                "price": float(r.get("最新价", 0)),
                "change_pct": float(r.get("涨跌幅", 0)),
                "volume_ratio": float(r.get("量比", 0)),
                "turnover_rate": float(r.get("换手率", 0)),
            })
    
    if results:
        df_new = pd.DataFrame(results)
        os.makedirs(DATA_DIR, exist_ok=True)
        if os.path.exists(TRACKER):
            df_old = pd.read_csv(TRACKER)
            df_combined = pd.concat([df_old, df_new], ignore_index=True)
        else:
            df_combined = df_new
        df_combined.to_csv(TRACKER, index=False)
        print(f"Tracker更新: {len(results)} 条记录")

def save_daily(df_spot):
    """保存每日快照"""
    today = datetime.now().strftime("%Y-%m-%d")
    snapshot = {
        "date": today,
        "time": datetime.now().strftime("%H:%M"),
        "stocks": {},
    }
    
    if df_spot is not None:
        for code, name in SYMBOLS.items():
            row = df_spot[df_spot["代码"] == code] if code.startswith("0") else None
            # Handle index separately
            if code == "000001":
                try:
                    idx = ak.stock_zh_index_daily(symbol=f"sh{code}")
                    if not idx.empty:
                        latest = idx.iloc[-1]
                        snapshot["stocks"][code] = {
                            "name": "上证指数",
                            "close": float(latest["close"]),
                        }
                except:
                    pass
            elif row is not None and not row.empty:
                r = row.iloc[0]
                snapshot["stocks"][code] = {
                    "name": name,
                    "price": float(r["最新价"]),
                    "change_pct": float(r["涨跌幅"]),
                }
    
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DAILY, "w") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
    print(f"每日快照已保存: {DAILY}")

def main():
    print(f"===== A股数据采集 {datetime.now()} =====")
    df_spot = fetch_quotes()
    if df_spot is not None:
        print(f"获取到 {len(df_spot)} 只股票行情")
    update_tracker(df_spot)
    save_daily(df_spot)
    print("===== 采集完成 =====")

if __name__ == "__main__":
    main()
