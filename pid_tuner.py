#!/usr/bin/env python3
"""
PID 参数推荐器 - 基于 Ziegler-Nichols 或性能指标给出建议
使用示例:
    python pid_tuner.py --data test.csv --ku 2.5 --tu 0.4
    python pid_tuner.py --data test.csv
"""

import argparse
import numpy as np
import pandas as pd

def recommend_zn(k_critical, t_critical):
    """Ziegler-Nichols 经验公式 (速度环 PID)"""
    Kp = 0.6 * k_critical
    Ti = 0.5 * t_critical   # 积分时间
    Td = 0.125 * t_critical  # 微分时间
    Ki = Kp / Ti
    Kd = Kp * Td
    return Kp, Ki, Kd

def recommend_from_overshoot(overshoot_pct, steady_error, final_target):
    """简单启发式: 根据超调和稳态误差给出调整方向"""
    suggestions = []
    if overshoot_pct > 10:
        suggestions.append("超调过大 → 减小 Kp 或 增大 Kd")
    elif overshoot_pct < 2:
        suggestions.append("响应过慢或爬升不足 → 增大 Kp")
    else:
        suggestions.append("超调量可接受，可微调 Kd 改善快速性")
    if steady_error > final_target * 0.03:  # 稳态误差超过目标3%
        suggestions.append("稳态误差大 → 增大 Ki")
    else:
        suggestions.append("稳态误差较小，Ki 合理")
    return suggestions

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="CSV 文件路径")
    parser.add_argument("--ku", type=float, help="临界增益 Ku (已知时直接使用 Z-N)")
    parser.add_argument("--tu", type=float, help="临界振荡周期 Tu (秒)")
    args = parser.parse_args()

    df = pd.read_csv(args.data)
    target = df['target_rpm'].values
    actual = df['actual_rpm'].values

    # 找到阶跃点
    step_idx = np.where(np.diff(target) > 0)[0]
    if len(step_idx) == 0:
        print("未检测到阶跃信号，无法推荐参数。")
        return
    start = step_idx[0] + 1
    final_target = target[start]
    actual_rel = actual[start:]

    overshoot_pct = (np.max(actual_rel) - final_target) / final_target * 100
    # 稳态误差 (最后2秒平均)
    last_vals = actual_rel[-int(len(actual_rel)*0.2):] if len(actual_rel)>10 else actual_rel
    steady_state = np.mean(last_vals)
    steady_error = abs(steady_state - final_target)

    print("\n===== PID 参数推荐 =====\n")
    if args.ku is not None and args.tu is not None:
        Kp, Ki, Kd = recommend_zn(args.ku, args.tu)
        print(f"基于 Ziegler-Nichols 法 (Ku={args.ku}, Tu={args.tu}) :")
        print(f"    Kp = {Kp:.4f}")
        print(f"    Ki = {Ki:.4f}")
        print(f"    Kd = {Kd:.4f}")
        print("\n建议将以上参数写入固件的 PID 宏定义中。")
    else:
        print("未提供临界参数 Ku/Tu，以下为基于当前响应的调整建议：")
        suggestions = recommend_from_overshoot(overshoot_pct, steady_error, final_target)
        for s in suggestions:
            print(f"  - {s}")
        print("\n如果需要精确 Z-N 参数，请先进行临界比例测试：")
        print("  1. 设 Ki=0, Kd=0，仅用 Kp 调节直到系统等幅振荡")
        print("  2. 记录此时的 Kp 为 Ku，振荡周期为 Tu")
        print("  3. 再次运行本脚本并提供 --ku 和 --tu")

if __name__ == "__main__":
    main()
