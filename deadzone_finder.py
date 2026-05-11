#!/usr/bin/env python3
"""
死区检测辅助脚本 - 通过开环输出不同 PWM 并观察转速是否变化来识别死区
假设单片机支持通过串口命令 'set_pwm <value>' 设置开环占空比。
用户需修改 send_pwm_command 函数以匹配自己的通信协议。
使用示例: python deadzone_finder.py --port /dev/cu.usbserial-1234 --baud 115200
"""

import serial
import argparse
import time
import sys

def send_pwm_command(ser, pwm_value):
    """
    发送命令设置开环 PWM (0-1000 表示 0%-100%)
    请根据你的固件协议修改此函数。
    示例：假设串口命令为 "pwm 500\n"
    """
    ser.write(f"pwm {pwm_value}\n".encode())
    # 等待电机响应稳定
    time.sleep(1)

def read_speed(ser):
    """读取一行数据并尝试解析转速 (actual_rpm)"""
    line = ser.readline().decode().strip()
    # 根据你的反馈格式解析，例如 "actual=120"
    if 'actual=' in line:
        parts = line.split(',')
        for p in parts:
            if 'actual=' in p:
                return float(p.split('=')[1])
    return None

def main():
    parser = argparse.ArgumentParser(description="死区检测")
    parser.add_argument("--port", required=True, help="串口设备")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--max_pwm", type=int, default=200, help="最大测试 PWM (0-1000)")
    parser.add_argument("--step", type=int, default=10, help="每次增加的 PWM 步长")
    args = parser.parse_args()

    try:
        ser = serial.Serial(args.port, args.baud, timeout=1)
        print(f"已连接 {args.port}，开始死区检测...")
    except Exception as e:
        print(f"串口打开失败: {e}")
        sys.exit(1)

    deadzone_start = None
    speed_at_pwm = {}

    try:
        for pwm in range(0, args.max_pwm + 1, args.step):
            print(f"\n设置 PWM = {pwm}，等待 1 秒...")
            send_pwm_command(ser, pwm)
            # 读取几次转速取平均
            speeds = []
            for _ in range(3):
                spd = read_speed(ser)
                if spd is not None:
                    speeds.append(spd)
                time.sleep(0.2)
            avg_speed = sum(speeds)/len(speeds) if speeds else 0
            speed_at_pwm[pwm] = avg_speed
            print(f"  测得转速: {avg_speed:.1f} RPM")
            # 判断是否开始转动 (转速 > 5 RPM 视为转动)
            if avg_speed > 5 and deadzone_start is None:
                deadzone_start = pwm - args.step if pwm > args.step else 0
                print(f"  >>> 开始转动的最小 PWM ≈ {deadzone_start}")
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        ser.close()

    if deadzone_start is not None:
        deadzone_comp = deadzone_start
        print(f"\n建议死区补偿值: {deadzone_comp} (PWM 单位)")
        print(f"请在固件中设置: #define PWM_DEADZONE_COMP {deadzone_comp}")
    else:
        print("未检测到明显转动，请检查电机连接或增大 max_pwm。")

if __name__ == "__main__":
    main()
