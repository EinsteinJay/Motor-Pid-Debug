#!/usr/bin/env python3
"""
串口数据采集器 - 实时接收电机响应数据并保存为 CSV
支持两种格式：
1. CSV: time_ms,target_rpm,actual_rpm,pwm_out,current_ma
2. 键值对: t=10, target=1000, actual=120, pwm=120, cur=50

使用示例:
    python serial_logger.py --port /dev/cu.usbserial-1234 --baud 115200 --output test.csv
"""

import serial
import argparse
import csv
import time
import sys
import re

def parse_line(line):
    """解析一行数据，返回字典 {time_ms, target_rpm, actual_rpm, pwm_out, current_ma}"""
    # 尝试 CSV 格式（无键名，纯数值，逗号分隔）
    parts = line.strip().split(',')
    if len(parts) >= 5 and parts[0].replace('.', '', 1).isdigit():
        try:
            return {
                'time_ms': float(parts[0]),
                'target_rpm': float(parts[1]),
                'actual_rpm': float(parts[2]),
                'pwm_out': float(parts[3]),
                'current_ma': float(parts[4]) if len(parts) > 4 else 0.0
            }
        except:
            pass

    # 尝试键值对格式: t=10, target=1000, actual=120, pwm=120, cur=50
    data = {}
    for pair in re.findall(r'(\w+)=([\d\.]+)', line):
        key, val = pair
        if key in ('t', 'time'):
            data['time_ms'] = float(val)
        elif key == 'target':
            data['target_rpm'] = float(val)
        elif key == 'actual':
            data['actual_rpm'] = float(val)
        elif key == 'pwm':
            data['pwm_out'] = float(val)
        elif key in ('cur', 'current'):
            data['current_ma'] = float(val)
    if all(k in data for k in ('time_ms', 'target_rpm', 'actual_rpm', 'pwm_out', 'current_ma')):
        return data
    return None

def main():
    parser = argparse.ArgumentParser(description="电机调试数据采集")
    parser.add_argument("--port", required=True, help="串口设备，如 /dev/cu.usbserial-xxx")
    parser.add_argument("--baud", type=int, default=115200, help="波特率")
    parser.add_argument("--output", default=f"step_response_{int(time.time())}.csv", help="输出 CSV 文件")
    parser.add_argument("--timeout", type=int, default=30, help="采集超时秒数")
    args = parser.parse_args()

    try:
        ser = serial.Serial(args.port, args.baud, timeout=1)
        print(f"已打开串口 {args.port} @ {args.baud} baud")
        print(f"开始记录数据，{args.timeout} 秒后自动结束...")
        print("请确保单片机已发起阶跃指令（如通过串口命令或按键触发）。")
        print("按 Ctrl+C 可提前结束。")
    except Exception as e:
        print(f"无法打开串口: {e}")
        sys.exit(1)

    data_rows = []
    start_time = time.time()
    end_time = start_time + args.timeout

    try:
        with open(args.output, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["time_ms", "target_rpm", "actual_rpm", "pwm_out", "current_ma"])

            while time.time() < end_time:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if not line:
                    continue
                print(f"[RECV] {line}")
                parsed = parse_line(line)
                if parsed:
                    row = [parsed['time_ms'], parsed['target_rpm'], parsed['actual_rpm'],
                           parsed['pwm_out'], parsed['current_ma']]
                    writer.writerow(row)
                    data_rows.append(row)
    except KeyboardInterrupt:
        print("\n用户中断采集")
    finally:
        ser.close()

    print(f"数据已保存至 {args.output}，共 {len(data_rows)} 条有效记录。")
    if len(data_rows) == 0:
        print("警告：未解析到任何有效数据，请检查串口输出格式。")
        print("支持的格式示例: '100,1000,980,450,120' 或 't=100, target=1000, actual=980, pwm=450, cur=120'")

if __name__ == "__main__":
    main()
