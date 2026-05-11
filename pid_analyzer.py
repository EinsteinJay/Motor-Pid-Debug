#!/usr/bin/env python3
"""
PID 性能分析器 - 读取 CSV 数据，计算指标并绘制阶跃响应曲线
使用示例: python pid_analyzer.py --data step_response.csv --plot response.png
"""

import argparse
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def analyze_step_response(csv_path, plot_path=None):
    df = pd.read_csv(csv_path)
    # 预期列名: time_ms, target_rpm, actual_rpm, pwm_out, current_ma
    if 'time_ms' not in df.columns or 'target_rpm' not in df.columns or 'actual_rpm' not in df.columns:
        print("错误：CSV 文件缺少必需列。需要列: 'time_ms', 'target_rpm', 'actual_rpm'")
        return

    time_s = df['time_ms'].values / 1000.0
    target = df['target_rpm'].values
    actual = df['actual_rpm'].values

    # 找到阶跃开始点（target 从 0 跳变到正值的索引）
    step_start_idx = np.where(np.diff(target) > 0)[0]
    if len(step_start_idx) == 0:
        print("未检测到阶跃信号，请确保阶跃时目标值有上升沿变化。")
        return
    start_idx = step_start_idx[0] + 1
    step_time = time_s[start_idx]
    final_target = target[start_idx]

    # 截取从阶跃开始到结束的数据
    t_rel = time_s[start_idx:] - step_time
    actual_rel = actual[start_idx:]

    # 稳态值（最后 2 秒平均值）
    steady_mask = t_rel >= (t_rel[-1] - 2.0) if len(t_rel) > 1 else np.ones_like(t_rel, dtype=bool)
    steady_state = np.mean(actual_rel[steady_mask])
    overshoot_pct = (np.max(actual_rel) - final_target) / final_target * 100

    # 上升时间: 10% -> 90%
    y_min = final_target * 0.10
    y_max = final_target * 0.90
    idx_10 = np.where(actual_rel >= y_min)[0]
    idx_90 = np.where(actual_rel >= y_max)[0]
    if len(idx_10) > 0 and len(idx_90) > 0:
        rise_time = t_rel[idx_90[0]] - t_rel[idx_10[0]]
    else:
        rise_time = np.nan

    # 调整时间: 进入 ±5% 误差带且不再离开
    error_band = final_target * 0.05
    within_band = np.abs(actual_rel - final_target) <= error_band
    settling_idx = None
    for i in range(len(within_band)):
        if within_band[i] and np.all(within_band[i:]):
            settling_idx = i
            break
    if settling_idx is not None:
        settling_time = t_rel[settling_idx]
    else:
        settling_time = np.nan

    # 稳态误差
    steady_error = abs(steady_state - final_target)

    print("====== PID 阶跃响应分析 ======")
    print(f"目标转速: {final_target:.1f} RPM")
    print(f"实际稳态值: {steady_state:.1f} RPM")
    print(f"超调量: {overshoot_pct:.2f}%")
    print(f"上升时间 (10%-90%): {rise_time:.3f} s" if not np.isnan(rise_time) else "上升时间: N/A")
    print(f"调整时间 (±5%): {settling_time:.3f} s" if not np.isnan(settling_time) else "调整时间: N/A")
    print(f"稳态误差: {steady_error:.2f} RPM")
    print("==============================")

    # 绘图
    if plot_path:
        plt.figure(figsize=(10, 6))
        plt.plot(t_rel, actual_rel, label="Actual RPM", linewidth=2)
        plt.axhline(y=final_target, color='r', linestyle='--', label="Target")
        plt.axhline(y=steady_state, color='g', linestyle=':', label="Steady State")
        plt.fill_between(t_rel, final_target - error_band, final_target + error_band,
                         alpha=0.2, label='±5% Band')
        plt.xlabel("Time (s)")
        plt.ylabel("Speed (RPM)")
        plt.title("Step Response")
        plt.legend()
        plt.grid(True)
        plt.savefig(plot_path, dpi=150)
        print(f"响应曲线图已保存至 {plot_path}")
        plt.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="CSV 数据文件路径")
    parser.add_argument("--plot", default="step_response.png", help="输出图片路径")
    args = parser.parse_args()
    analyze_step_response(args.data, args.plot)
