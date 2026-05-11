# Motor PID Tuner

半自动电机 PID 调试工具集，适用于 STM32 等单片机控制的直流电机、BLDC 电机系统。特别针对管道机器人等工程应用场景设计。

## 功能特性

- 📊 **串口数据采集** - 实时记录电机响应数据
- 📈 **性能分析** - 自动计算超调、上升时间、调整时间、稳态误差
- 🎯 **PID 参数推荐** - 基于 Ziegler-Nichols 方法或启发式规则
- 🔧 **死区检测** - 自动识别 PWM 死区并给出补偿值
- 🛡️ **安全检查** - 过流、堵转检测
- 📝 **报告生成** - 一键生成 Markdown 调试报告

## 工程级特性

| 功能 | 说明 |
|------|------|
| 死区补偿 | 识别 PWM 空区，提高低速控制精度 |
| 积分限幅 | 防止积分饱和，避免超调 |
| 抗积分饱和 | 输出饱和时冻结积分累积 |
| 堵转检测 | 实时监测堵转状态，保护电机 |
| 过流保护 | 电流超限报警 |
| 长电缆压降补偿 | 针对管道机器人长距离供电优化 |

## 安装依赖

```bash
pip install pyserial matplotlib pandas numpy
```

## 快速开始

### 1. 准备单片机固件

确保 STM32 固件通过串口输出调试数据，支持格式：
- CSV: `time_ms,target_rpm,actual_rpm,pwm_out,current_ma`
- 键值对: `t=100,target=1000,actual=980,pwm=450,cur=120`

### 2. 采集阶跃响应数据

```bash
python scripts/serial_logger.py --port /dev/cu.usbserial-1234 --baud 115200 --output test.csv
```

### 3. 分析性能

```bash
python scripts/pid_analyzer.py --data test.csv --plot response.png
```

### 4. 获取 PID 参数建议

```bash
# 已知临界参数时使用 Z-N 法
python scripts/pid_tuner.py --data test.csv --ku 2.5 --tu 0.4

# 或仅基于当前响应给出调整建议
python scripts/pid_tuner.py --data test.csv
```

### 5. 生成最终报告

```bash
python scripts/generate_report.py --data test.csv --kp 1.25 --ki 0.62 --kd 0.28 --output report.md
```

## 文件结构

```
motor-pid-tuner/
├── SKILL.md                    # OpenClaw 技能定义
├── README.md                   # 本文件
├── scripts/
│   ├── serial_logger.py        # 串口数据采集
│   ├── pid_analyzer.py         # 性能分析 + 绘图
│   ├── pid_tuner.py            # PID 参数推荐
│   ├── deadzone_finder.py      # 死区检测
│   ├── safety_check.py         # 安全检测
│   └── generate_report.py      # 报告生成
└── references/
    └── pid_formulas.md         # PID 公式参考
```

## 固件配置示例

根据调试结果，在单片机固件中配置：

```c
#define PID_KP 1.25f
#define PID_KI 0.62f
#define PID_KD 0.28f
#define PWM_DEADZONE_COMP 15          // 死区补偿
#define MAX_PWM_OUTPUT 800            // 最大占空比
#define INTEGRAL_LIMIT 240.0f         // 积分限幅
#define ANTI_WINDUP_ENABLE 1          // 抗积分饱和
#define STALL_RPM_ERROR 200           // 堵转判定误差
#define STALL_TIMEOUT_MS 500          // 堵转判定时间
```

## 长电缆压降补偿（管道机器人专用）

若线阻 R 已知，可在固件中实现：

```c
pwm_out = pid_out + (current * R) / V_bus * MAX_PWM_OUTPUT;
```

## 许可证

MIT License

## 作者

[Your Name]

## 致谢

感谢 OpenClaw 社区提供的技能框架支持。
