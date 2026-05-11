# PID Control Reference

## Ziegler-Nichols Tuning Table

The Ziegler-Nichols method provides a systematic approach to PID tuning based on critical gain (Ku) and oscillation period (Pu).

### Classic Z-N Formulas

| Controller | Kp      | Ki           | Kd           |
|------------|---------|--------------|--------------|
| P          | 0.5 Ku  | -            | -            |
| PI         | 0.45 Ku | 1.2 Kp / Pu  | -            |
| PID        | 0.6 Ku  | 2.0 Kp / Pu  | Kp × Pu / 8  |

### Less Aggressive (Reduced Overshoot)

| Controller | Kp      | Ki           | Kd           |
|------------|---------|--------------|--------------|
| PID        | 0.2 Ku  | 2.0 Kp / Pu  | Kp × Pu / 3  |

## Critical Gain Test Procedure

1. Set Ki = 0, Kd = 0 (pure proportional control)
2. Gradually increase Kp until system shows sustained oscillations
3. Record:
   - **Ku** = Kp value at oscillation
   - **Pu** = Period of oscillation (seconds)

**Warning:** System becomes unstable during this test. Ensure safe operating conditions.

## PID Control Equations

### Continuous Time

```
u(t) = Kp × e(t) + Ki × ∫e(t)dt + Kd × de(t)/dt
```

Where:
- u(t) = Control output
- e(t) = Error (setpoint - actual)
- Kp = Proportional gain
- Ki = Integral gain
- Kd = Derivative gain

### Discrete Time (Position Form)

```
u[n] = Kp × e[n] + Ki × Ts × Σe[i] + Kd × (e[n] - e[n-1]) / Ts
```

Where Ts is the sampling period.

### Discrete Time (Velocity Form)

```
Δu[n] = Kp × (e[n] - e[n-1]) + Ki × Ts × e[n] + Kd × (e[n] - 2e[n-1] + e[n-2]) / Ts
```

## Anti-Windup Techniques

### Integral Clamping

Limit integral term to prevent windup:

```c
integral = constrain(integral, -integral_max, integral_max);
```

### Conditional Integration

Only integrate when:
- Output is not saturated, AND
- Error is small (|e| < threshold)

### Back-Calculation

When output saturates, reduce integral by:

```
integral += Ki × error × Ts + (1/Tt) × (sat_output - unsat_output)
```

Where Tt is the tracking time constant.

## Performance Metrics

### Overshoot

```
Overshoot % = (Peak - Final) / Final × 100%
```

### Rise Time (10% → 90%)

Time for response to go from 10% to 90% of final value.

### Settling Time

Time for response to enter and stay within ±2% (or ±5%) of final value.

### Steady-State Error

```
Ess = Setpoint - Final_Value
```

## Tuning Tips

### Velocity Loop Tuning

1. Start with Kp only
2. Increase until slight oscillation
3. Add Ki to eliminate steady-state error
4. Add Kd if overshoot is excessive

### Position Loop Tuning

1. Tune inner velocity loop first
2. Start position Kp conservative
3. Position loop typically slower than velocity loop
4. Consider feedforward for tracking

### Common Issues

| Symptom                | Cause                    | Solution                          |
|------------------------|--------------------------|-----------------------------------|
| Slow response          | Kp too low               | Increase Kp                       |
| Excessive overshoot    | Kp too high or Kd low    | Decrease Kp or increase Kd        |
| Oscillations           | Ki too high              | Decrease Ki                       |
| Steady-state error     | Ki too low or zero       | Increase Ki                       |
| Noisy output           | Kd too high              | Decrease Kd or add filter         |
| Integral windup        | Large setpoint changes   | Add anti-windup                   |

## Motor-Specific Considerations

### DC Motors

- Back-EMF provides natural damping
- Current loop often inner to velocity loop
- Watch for current saturation at startup

### BLDC Motors

- Six-step or FOC control
- Electrical dynamics faster than mechanical
- Consider torque ripple effects

### Stepper Motors

- Open-loop vs closed-loop
- Microstepping affects resolution
- Watch for missed steps (need encoder)

## Digital Implementation Notes

### Sampling Rate

- Rule of thumb: 10-20× bandwidth
- Typical: 1-10 kHz for motor control
- Higher for current loop, lower for position

### Numerical Precision

- Use fixed-point or floating-point appropriately
- Watch for integral term overflow
- Consider delta-time variation

### Derivative Kick

Avoid derivative on setpoint change:

```c
// Bad: derivative on error
derivative = (error - last_error) / dt;

// Good: derivative on measurement
derivative = -(measurement - last_measurement) / dt;
```
