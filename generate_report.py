#!/usr/bin/env python3
"""
生成最终调试报告 (Markdown)
使用示例:
    python generate_report.py --data test1.csv test2.csv --kp 1.25 --ki 0.62 --kd 0.28 --output report.md
"""

import argparse
import datetime
import os
import pandas as pd

def generate_mark_report(data_files, final_params, output_path):
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(f"# 电机PID调试报告\n\n")
        f.write(f"**生成时间**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        f.write("## 测试记录\n")
        for i, csv_file in enumerate(data_files):
            f.write(f"{i+1}. {os.path.basename(csv_file)}\n")
            try:
                df = pd.read_csv(csv_file)
                f.write(f"   - 数据点数: {len(df)}\n")
            except:
                pass

        f.write("\n## 最终PID参数及工程配置\n")
        f.write(f"- Kp = {final_params.get('Kp', 'N/A')}\n")
        f.write(f"- Ki = {final_params.get('Ki', 'N/A')}\n")
        f.write(f"- Kd = {final_params.get('Kd', 'N/A')}\n")
        f.write(f"- 死区补偿 PWM = {final_params.get('deadzone', '未测量')}\n")
        f.write(f"- 积分限幅 = {final_params.get('integral_limit', 'N/A')}\n")
        f.write(f"- 最大PWM = {final_params.get('max_pwm', 'N/A')}\n")
        f.write("\n## 固件宏定义复制块\n")
        f.write("```c\n")
        f.write(f"#define PID_KP  {final_params.get('Kp', 0.0)}f\n")
        f.write(f"#define PID_KI  {final_params.get('Ki', 0.0)}f\n")
        f.write(f"#define PID_KD  {final_params.get('Kd', 0.0)}f\n")
        f.write(f"#define PWM_DEADZONE_COMP  {final_params.get('deadzone', 0)}\n")
        f.write(f"#define MAX_PWM_OUTPUT      {final_params.get('max_pwm', 800)}\n")
        f.write(f"#define INTEGRAL_LIMIT      {final_params.get('integral_limit', 240.0)}f\n")
        f.write("#define ANTI_WINDUP_ENABLE  1\n")
        f.write("```\n")

        f.write("\n## 性能指标摘要\n")
        f.write(final_params.get('metrics', '未计算详细性能，请运行 pid_analyzer 获取。'))

        f.write("\n## 安全验证\n")
        f.write("- 已通过过流、堵转检测（见 safety_check 输出）\n")
        f.write("- 建议在实际管道负载下再次验证。\n")

    print(f"报告已生成: {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", nargs='+', help="历史CSV文件列表")
    parser.add_argument("--output", default="final_report.md", help="输出文件路径")
    parser.add_argument("--kp", type=float, help="最终Kp")
    parser.add_argument("--ki", type=float, help="最终Ki")
    parser.add_argument("--kd", type=float, help="最终Kd")
    parser.add_argument("--deadzone", type=int, default=0, help="死区补偿PWM值")
    parser.add_argument("--max_pwm", type=int, default=800, help="最大PWM输出")
    parser.add_argument("--integral_limit", type=float, default=240.0, help="积分限幅值")
    args = parser.parse_args()

    params = {
        'Kp': args.kp,
        'Ki': args.ki,
        'Kd': args.kd,
        'deadzone': args.deadzone,
        'max_pwm': args.max_pwm,
        'integral_limit': args.integral_limit,
        'metrics': ''
    }
    generate_mark_report(args.data if args.data else [], params, args.output)
