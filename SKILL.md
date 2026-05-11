---
name: motor-pid-tuner
description: 半自动电机PID调试技能。通过串口采集电机阶跃响应数据（转速/位置/电流），在本地绘图分析，计算超调、上升时间、稳态误差，并基于Ziegler-Nichols或试凑法推荐PID参数。支持工程级高级功能：死区补偿、积分限幅、抗积分饱和、堵转检测、过流保护、长电缆压降补偿。用户手动修改固件参数并烧录后，可再次测试迭代。适用于管道机器人等工程级电机控制。
---

# 半自动电机 PID 调试器（工程级）

## 触发条件

用户提及以下任意关键词时激活本技能：
- PID调试、整定参数、调PID
- 电机响应不好、超调大、震荡
- 需要分析阶跃响应数据
- 串口采集转速数据画图
- 死区补偿、抗积分饱和、堵转检测

## 使用流程（半自动）

本技能**不自动烧录**，只负责数据采集、分析、参数推荐。用户手动完成编译和烧录。

### 第一步：准备工作

1. **确保单片机固件已烧录**（用户手动使用 Keil + ST-Link 烧录任意版本的控制固件）。
2. **固件输出格式要求**：
   单片机需实时输出调试数据，支持以下两种格式之一：
   - **CSV 格式**：首行为列名，例如 `time_ms,target_rpm,actual_rpm,pwm_out,current_ma`，后续每行为数值。
   - **键值对格式**：每行形如 `t=10, target=1000, actual=120, pwm=120, cur=50`。
   > 如果您的固件输出格式不同，请修改 `scripts/serial_logger.py` 中的解析正则表达式（约第40行）。
3. **硬件连接**：将 STM32 的串口（TX/RX/GND）通过 USB 转 TTL 模块连接到 Mac。

### 第二步：采集阶跃响应数据

运行 `scripts/serial_logger.py`，按照提示设置串口号（如 `/dev/cu.usbserial-xxx`）、波特率（例如 115200），并执行一次阶跃测试（例如从 0 转速阶跃到目标转速 1000 RPM）。

```bash
python scripts/serial_logger.py --port /dev/cu.usbserial-1234 --baud 115200 --output test1.csv
```

**用户操作**：
- 在单片机端发起阶跃指令（可通过串口命令或按键触发）。
- 等待约 5~10 秒采集完响应过程。

### 第三步：分析性能与推荐参数

#### 3.1 计算性能指标并绘图

```bash
python scripts/pid_analyzer.py --data test1.csv --plot response.png
```

**输出示例**：

```
====== PID 阶跃响应分析 ======
目标转速: 1000.0 RPM
实际稳态值: 985.3 RPM
超调量: 12.5%
上升时间 (10%-90%): 0.245 s
调整时间 (±5%): 0.520 s
稳态误差: 14.7 RPM
==============================
响应曲线图已保存至 response.png
```

#### 3.2 获取 PID 参数推荐

```bash
# 已知临界增益和周期（需提前通过临界比例测试获得）
python scripts/pid_tuner.py --data test1.csv --ku 2.5 --tu 0.4

# 或仅提供数据，获得调整方向建议
python scripts/pid_tuner.py --data test1.csv
```

#### 3.3 死区检测（可选）

```bash
python scripts/deadzone_finder.py --port /dev/cu.usbserial-1234
```

该脚本将通过开环输出不同 PWM 值，观察电机启动时的最小 PWM，自动估算死区补偿值。

#### 3.4 安全检查

```bash
python scripts/safety_check.py --data test1.csv
```

脚本默认阈值：最大电流 3000 mA，堵转转速误差 200 RPM 且持续 500 ms。您可以根据电机参数修改脚本开头的 CURRENT_MAX_MA、STALL_RPM_ERROR、STALL_TIMEOUT_MS 变量。

### 第四步：手动修改固件参数

根据推荐参数，打开 Keil 工程，修改 PID 参数定义（例如在 pid.h 或 main.c 中）。建议至少包含以下宏：

```c
#define PID_KP 1.25f
#define PID_KI 0.62f
#define PID_KD 0.28f
#define PWM_DEADZONE_COMP 15          // 死区补偿值（PWM 单位）
#define MAX_PWM_OUTPUT 800            // 最大占空比（80% of 1000）
// 积分限幅建议值：MAX_PWM_OUTPUT * 0.3 或根据公式 MAX_PWM_OUTPUT / (Ki * Ts)
#define INTEGRAL_LIMIT 240.0f
// 抗积分饱和使能
#define ANTI_WINDUP_ENABLE 1
// 堵停检测阈值（转速误差 > 200 RPM 且持续 500ms）
#define STALL_RPM_ERROR 200
#define STALL_TIMEOUT_MS 500
```

**长电缆压降补偿（管道机器人特定）**：
若线阻 R 已知（单位 Ω），电机电流 I（单位 A），供电电压 V_bus（单位 V），可在固件中实现：
```
pwm_out = pid_out + (I * R) / V_bus * MAX_PWM_OUTPUT
```
推荐将此补偿值增加到最终输出，以提高低速大扭矩时的控制精度。

重新编译工程，手动点击 ST-Link 烧录按钮。

### 第五步：再次测试，迭代

重复第二步到第四步，直到满足性能要求（例如超调 < 5%，稳态误差 < 2%，无震荡）。

### 第六步：生成最终报告

```bash
python scripts/generate_report.py --data test1.csv test2.csv test3.csv --kp 1.25 --ki 0.62 --kd 0.28 --output final_report.md
```

报告将包含历次测试记录、最终参数、性能指标和建议。

---

## 工程级高级功能说明

| 功能 | 描述 | 在Skill中的体现 |
|------|------|-----------------|
| 死区补偿 | 识别PWM空区并自动添加到输出 | `deadzone_finder.py`输出补偿值，固件使用`PWM_DEADZONE_COMP` |
| 积分限幅 | 防止积分项过大导致饱和 | 推荐`INTEGRAL_LIMIT`计算公式 |
| 抗积分饱和 | 输出饱和时冻结积分 | 固件中通过`ANTI_WINDUP_ENABLE`实现 |
| 堵转检测 | 判断电机是否堵转并报警 | `safety_check.py`检测日志，固件通过阈值比较实现保护 |
| 过流保护 | 限制最大电流 | `safety_check.py`分析电流，固件实现硬件或软件过流保护 |
| 长电缆压降补偿 | 补偿线路电阻造成的电压损失 | SKILL.md提供补偿公式，固件可自行集成 |

---

## 依赖安装

在终端执行：

```bash
pip install pyserial matplotlib pandas numpy
```

---

## 常见问题排查

| 现象 | 可能原因 | 解决方式 |
|------|----------|----------|
| 串口无数据 | 波特率不匹配或接线错误 | 检查设备管理器串口号，确认TX→RX、GND→GND |
| 解析不到数值 | 输出格式不符 | 修改`serial_logger.py`解析正则，或改用CSV格式 |
| 超调始终过大 | Kp太大或Kd太小 | 使用`pid_tuner.py`建议，降低Kp或增加Kd |
| 稳态误差大 | Ki太小或积分限幅过低 | 增加Ki，或调高`INTEGRAL_LIMIT` |
| 电机嗡嗡响 | Kd过大或PWM频率低 | 降低Kd，提高PWM频率（若可调） |

---

## 输出示例

调试结束时，用户将得到：

- 一组最终PID参数及高级配置宏
- 阶跃响应曲线图（PNG）
- 性能指标对比表
- 安全验证记录（最大电流、堵转测试）

用户可直接将宏定义复制到Keil工程中，重新烧录即可使用。

---

## 后续升级路径

本技能当前为半自动版本，后续可扩展为全自动：

1. 自动调用Keil命令行编译（`keil_builder.py`）
2. 自动调用STM32CubeProgrammer烧录（`stm32cubeprog_flasher.py`）
3. 参数自动写入EEPROM或通过串口在线更新
4. 闭环自动迭代直至满足指标

当用户需要全自动版本时，可要求技能升级。

---

## Resources

### scripts/
- `serial_logger.py` - 串口数据采集，支持CSV/键值对格式
- `pid_analyzer.py` - 性能指标计算 + 自动绘图（Mac自动打开）
- `pid_tuner.py` - Z-N整定及试凑法建议
- `deadzone_finder.py` - PWM死区自动检测
- `safety_check.py` - 过流/堵转安全检查
- `generate_report.py` - 生成Markdown调试报告

### references/
- `pid_formulas.md` - Z-N公式、抗饱和技术、积分限幅计算
