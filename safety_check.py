#!/usr/bin/env python3
"""
安全检测 - 分析日志中电流和转速异常
使用示例: python safety_check.py --data test.csv
"""

import pandas as pd
import argparse

# 用户可根据电机参数修改以下阈值
CURRENT_MAX_MA = 3000        # 最大允许电流 (mA)
STALL_RPM_ERROR = 200        # 堵转判定：目标与实际转速差超过此值 (RPM)
STALL_TIMEOUT_MS = 500       # 堵转持续时间超过此值 (毫秒)

def check_safety(csv_path):
    df = pd.read_csv(csv_path)

    # 过流检测
    if 'current_ma' in df.columns:
        max_current = df['current_ma'].max()
        if max_current > CURRENT_MAX_MA:
            print(f"⚠️ 警告：最大电流 {max_current:.0f} mA 超过阈值 {CURRENT_MAX_MA} mA，有过流风险！")
        else:
            print(f"✅ 电流正常，最大 {max_current:.0f} mA")
    else:
        print("未找到电流列 'current_ma'，跳过过流检测。")

    # 堵转检测: 当目标转速高而实际转速低且持续超过 STALL_TIMEOUT_MS
    if 'target_rpm' in df.columns and 'actual_rpm' in df.columns and 'time_ms' in df.columns:
        error = df['target_rpm'] - df['actual_rpm']
        high_error = (error > STALL_RPM_ERROR)
        # 查找连续高误差的区间
        in_stall = False
        stall_start = None
        stall_detected = False
        for i, val in enumerate(high_error):
            if val and not in_stall:
                in_stall = True
                stall_start = df['time_ms'].iloc[i]
            elif not val and in_stall:
                duration = df['time_ms'].iloc[i] - stall_start
                if duration > STALL_TIMEOUT_MS:
                    print(f"⚠️ 堵停检测: 转速误差超过 {STALL_RPM_ERROR} RPM 持续 {duration:.0f} ms")
                    stall_detected = True
                in_stall = False
        if not stall_detected:
            print("✅ 未检测到明显堵转。")
    else:
        print("缺少 time_ms/target_rpm/actual_rpm 列，跳过堵转检测。")

    print("安全检测完成。")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="CSV 数据文件")
    args = parser.parse_args()
    check_safety(args.data)
