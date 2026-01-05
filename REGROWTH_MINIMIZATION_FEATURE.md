# 🎯 Tumor Regrowth Minimization Feature

## What's New?

The optimizer now **minimizes tumor regrowth events** in addition to overall survival rates!

---

## The Problem (From Your Image)

Looking at your survival rate graph, all three treatment strategies (MTD, LDC, CS) show:
1. ✅ Initial drops in tumor survival
2. ⚠️ **Upward bumps** - tumor regrowth events
3. Then more decline

Those **upward curves are tumor regrowth** - the cancer bouncing back between treatments!

---

## The Solution

The code now detects and penalizes these regrowth events:

### What It Detects:

1. **Regrowth Events**: Any time survival rate increases (upward slope)
2. **Regrowth Magnitude**: How much the tumor regrows
3. **Number of Events**: How many separate regrowth episodes occur
4. **Regrowth Duration**: What percentage of time tumor is regrowing
5. **Maximum Regrowth**: The worst single regrowth event

### What It Optimizes:

The objective function now has **5 components**:

```python
Objective = -(
    1.0 × Final Survival Rate        # Original
  + 0.3 × Average Survival Rate      # Original
  + 0.1 × Area Under Curve           # Original
  + 0.5 × Regrowth Penalty           # 🆕 NEW!
) + Monotonic Bonus                  # 🆕 NEW!
```

**Regrowth Penalty includes:**
- Total amount of regrowth across all events
- Number of separate regrowth episodes (more events = worse)
- Worst single regrowth magnitude
- Percentage of time spent regrowing

**Monotonic Bonus:**
- Rewards smooth, continuous decline without regrowth
- Bonus points for treatments that keep tumor declining steadily

---

## Example: What Gets Penalized

### ❌ Bad Treatment (High Penalty):
```
Day 0:  100% ─┐
Day 15:  70%  │ Drop (good)
Day 20:  80%  │ ⚠️ REGROWTH +10% (BAD!)
Day 30:  45%  │ Drop again
Day 35:  55%  │ ⚠️ REGROWTH +10% (BAD!)
Day 75:  10%  └ Final
```
**Penalty:** 2 regrowth events, total +20% regrowth magnitude

### ✅ Good Treatment (Low Penalty):
```
Day 0:  100% ─┐
Day 15:  70%  │ Drop
Day 30:  45%  │ Drop
Day 45:  25%  │ Drop
Day 60:  15%  │ Drop
Day 75:  10%  └ Drop
```
**Penalty:** 0 regrowth events
**Bonus:** +5 points for smooth monotonic decline!

---

## How It Works in the Code

### Location: `comsol_optimization_loop.py`

**Function:** `calculate_objective_from_survival_rates()`

**Key Algorithm:**
```python
# Calculate slopes between time points
slopes = np.diff(survival_rates) / np.diff(times)

# Find regrowth events (positive slopes = bad!)
regrowth_indices = where(slopes > 0)

# Calculate penalty components:
1. Total regrowth magnitude
2. Number of separate events
3. Maximum single event
4. Duration of regrowth

# Add to objective (penalize regrowth)
objective -= 0.5 × regrowth_penalty
```

---

## Configuration

### Enabled by Default ✅

The feature is **ON by default** because minimizing regrowth is clinically important!

### To Disable (if needed):

In `comsol_optimization_loop.py`, line ~509:
```python
# Current (enabled):
objective = calculate_objective_from_survival_rates(results, penalize_regrowth=True)

# To disable:
objective = calculate_objective_from_survival_rates(results, penalize_regrowth=False)
```

### To Adjust Weights:

In `calculate_objective_from_survival_rates()`, around line ~360:
```python
# Current weights:
regrowth_penalty = (
    0.5 * total_regrowth +      # Can increase to 1.0 for more penalty
    2.0 * regrowth_events +      # Penalty per event
    0.3 * max_regrowth +         # Penalty for worst event
    0.1 * regrowth_duration      # Penalty for duration
)

# And in final objective:
objective = -(
    1.0 * final_survival +
    0.3 * avg_survival +
    0.1 * normalized_auc * 100 +
    0.5 * regrowth_penalty       # Can increase to 1.0 for stronger effect
) + monotonic_bonus
```

---

## Expected Results

With this feature, BO will find treatment schedules that:

### Before (without regrowth minimization):
- ✅ Low final tumor burden
- ⚠️ May have multiple regrowth events
- ⚠️ Bumpy survival curve

### After (with regrowth minimization):
- ✅ Low final tumor burden
- ✅ Minimal or no regrowth events
- ✅ Smoother, more sustained decline
- ✅ Better control throughout treatment period

---

## Monitoring During Optimization

When running, you'll see output like:

```
Iteration 5/20
  Suggested schedule:
    Day 0.0: Dose = 35.20 mg, Next in 7.5 days
    ...
  ⚠ Regrowth detected: 2 event(s), total magnitude: 8.50%, max: 5.20%
  Final survival rate: 12.34%
  Objective: -18.45
```

This tells you:
- **2 regrowth events** were detected
- **8.50%** total tumor regrowth
- **5.20%** was the worst single regrowth

The optimizer will learn to avoid these patterns!

---

## Clinical Significance

### Why Minimize Regrowth?

1. **Patient Outcomes**: Sustained tumor reduction is better than yo-yo effect
2. **Resistance**: Regrowth may indicate emerging resistance
3. **Quality of Life**: Fewer ups and downs = more predictable treatment
4. **Dosing Strategy**: Reveals optimal timing to prevent regrowth

### What BO Might Discover:

- **Optimal intervals**: Not too long (allows regrowth) or too short (ineffective)
- **Optimal doses**: Strong enough to prevent regrowth without excess toxicity
- **Timing patterns**: When tumor is most vulnerable vs. when it rebounds

---

## Comparison with Your Graph

Your graph shows:
- **MTD (red)**: Has regrowth around day 30-40
- **LDC (green)**: Multiple small regrowth events
- **CS (blue)**: Initial slight regrowth around day 5

**BO with regrowth minimization** will try to find a strategy that:
- Matches or beats these in final survival rate
- **AND** has fewer/smaller regrowth events
- Resulting in a smoother, more sustained decline

---

## Testing the Feature

### Test 1: Run with Regrowth Minimization ON (default)
```bash
python comsol_optimization_loop.py
```

### Test 2: Run with Regrowth Minimization OFF (for comparison)
```python
# In comsol_optimization_loop.py, change line ~509:
objective = calculate_objective_from_survival_rates(results, penalize_regrowth=False)
```

Then run again and **compare results**:
- Which gives lower final survival?
- Which has smoother curves?
- Which has fewer regrowth events?

---

## Summary

✅ **Implemented** - Ready to use now!
✅ **Enabled by default** - No configuration needed
✅ **Clinically motivated** - Based on your observation from the graph
✅ **Gryffin-compatible** - Works with both Gryffin and fallback BO
✅ **Tunable** - Can adjust weights if needed

The optimizer will now find treatment schedules that **minimize tumor regrowth** while achieving low overall survival rates!

---

## Questions?

**Q: Will this slow down optimization?**
A: No! It's just additional calculations on the survival curve data.

**Q: Can I emphasize regrowth minimization more?**
A: Yes! Increase the weight from 0.5 to 1.0 in the objective function.

**Q: What if my COMSOL model doesn't show regrowth?**
A: That's fine! The penalty will be zero and the feature won't affect results.

**Q: Can I see the regrowth penalty values?**
A: Yes! The code prints warnings when significant regrowth is detected.

---

## Next Steps

1. ✅ Feature is implemented and ready
2. ✅ Run optimization as normal
3. ✅ Monitor for regrowth detection messages
4. ✅ Compare optimized schedule with manual strategies (MTD, LDC, CS)
5. ✅ Expect smoother survival curves with less regrowth!

Good luck with your optimization! 🚀

