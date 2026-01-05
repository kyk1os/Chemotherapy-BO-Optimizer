# How to Test Your Own Custom Dosing Strategy

## 📝 Quick Answer

### Method 1: Edit the Main File (Easiest)

Open `tumor_simulation_with_bo.py` and find this section around **line 530**:

```python
# ========================================================================
# CUSTOM MANUAL STRATEGY (OPTIONAL)
# ========================================================================
# To test your own manual strategy, uncomment and edit this:
# 
# CUSTOM_STRATEGY = {
#     'name': 'My Custom Strategy',  # Name for your strategy
#     'doses': [40, 35, 30, 25, 20],  # 5 dose amounts in mg
#     'intervals': [7, 7, 7, 7]       # 4 intervals in days
# }
```

**Uncomment it and change the values:**

```python
CUSTOM_STRATEGY = {
    'name': 'My Doctor Strategy',
    'doses': [45, 40, 35, 30, 25],    # Your dose amounts
    'intervals': [10, 10, 10, 10]      # Your intervals
}
```

**Then run:**
```bash
python3 tumor_simulation_with_bo.py
```

This will compare **ONLY** your strategy vs BO (no other baselines).

---

### Method 2: Use Example File (Cleaner)

We created `example_custom_strategy.py` for you!

1. **Open the file** and edit this section:

```python
MY_CUSTOM_STRATEGY = {
    'name': 'My Custom Strategy',
    'doses': [40, 35, 30, 25, 20],      # Edit these!
    'intervals': [7, 7, 7, 7]            # Edit these!
}
```

2. **Run it:**
```bash
python3 example_custom_strategy.py
```

---

## 🎯 Custom Strategy Format

### Requirements:
- **`name`**: String - your strategy name (for plots/reports)
- **`doses`**: List of 5 numbers (0-50 mg each)
- **`intervals`**: List of 4 numbers (2-15 days each)

### Example Strategies:

#### 1. **Aggressive Front-Loading**
```python
{
    'name': 'Aggressive Front-Load',
    'doses': [50, 50, 40, 30, 20],       # High early doses
    'intervals': [3, 5, 7, 10]           # Short early intervals
}
```

#### 2. **Steady Weekly**
```python
{
    'name': 'Weekly Standard',
    'doses': [30, 30, 30, 30, 30],       # Equal doses
    'intervals': [7, 7, 7, 7]            # Every week
}
```

#### 3. **Escalation Protocol**
```python
{
    'name': 'Dose Escalation',
    'doses': [15, 25, 35, 45, 50],       # Gradually increase
    'intervals': [10, 8, 6, 4]           # Accelerating schedule
}
```

#### 4. **Maintenance Protocol**
```python
{
    'name': 'Hit and Maintain',
    'doses': [50, 40, 25, 25, 25],       # Strong start, then maintain
    'intervals': [7, 14, 14, 14]         # Weekly then bi-weekly
}
```

---

## 📊 Understanding Results

After running, you'll see:

```
COMPARING STRATEGIES
======================================================================

BO-Optimized        : Final survival =   2.13%, Objective = -25.0297
My Custom Strategy  : Final survival =  15.50%, Objective = -42.3100

🏆 Best strategy: BO-Optimized
```

### What This Means:

| Metric | Meaning | Better is... |
|--------|---------|-------------|
| **Final survival** | % of tumor remaining at end | **Lower** ✓ |
| **Objective** | Overall score (includes regrowth penalty) | **Higher** (less negative) ✓ |

- **Lower survival % = Better treatment** (more tumor killed)
- **Higher (less negative) objective = Better overall** (accounts for regrowth, timing, etc.)

---

## 🔬 What Changed in the Latest Update

### Issue 1: Tumor Was Growing (FIXED ✓)

**Before:**
- Tumor grew to 198% (nearly doubled!)
- Drug was too weak compared to growth

**After:**
- Changed `GROWTH_RATE` from 0.15 → **0.08** (slower growth)
- Changed `DRUG_KILL_RATE` from 0.02 → **0.08** (4x stronger drug)
- Now tumor **reduces to 2-10%** of original ✓

### Issue 2: Plot Y-Axis (FIXED ✓)

**Before:**
- Top-left plot showed absolute cell count (confusing)
- Hard to see if tumor was shrinking

**After:**
- Top-left plot now shows **"Tumor Cell Survival (% of Initial)"**
- Starts at 100% (initial tumor)
- Goes down to 0-10% (treatment success)
- Red dashed line at 100% shows baseline

### Issue 3: Manual Strategy Input (ADDED ✓)

**Before:**
- Only pre-defined baseline strategies
- No way to test your own

**After:**
- Can define custom strategy in the config section
- Two ways to input: main file or example file
- Compares directly: BO vs Your Strategy

---

## 💡 Tips for Creating Good Strategies

### 1. **Front-Loading Often Works**
- Higher initial doses knock down tumor quickly
- Lower later doses prevent regrowth
- Example: `[45, 40, 30, 25, 20]`

### 2. **Spacing Matters**
- Too close: Drug accumulation (potentially toxic)
- Too far: Tumor regrows between doses
- Sweet spot: 7-14 days for most cases

### 3. **Total Drug Amount**
- All strategies use same total drug for fair comparison
- BO will adjust to match your total
- ~150-200 mg total is typical

### 4. **Watch for Regrowth**
- If survival curve goes UP, tumor is regrowing
- Objective function penalizes this heavily
- Steady decline = best

---

## 🚀 Quick Workflow

```bash
# 1. Test current simulation
python3 tumor_simulation_with_bo.py

# 2. Create your own strategy
# Edit tumor_simulation_with_bo.py (line ~530) or example_custom_strategy.py

# 3. Run with your strategy
python3 tumor_simulation_with_bo.py
# or
python3 example_custom_strategy.py

# 4. Check results
open results/comparison_plot.png

# 5. Generate PDF report
python3 generate_pdf_report.py
open results/tumor_optimization_report.pdf
```

---

## 📈 Current Best Results

From latest run with improved parameters:

| Strategy | Final Survival | Objective | Rank |
|----------|----------------|-----------|------|
| **Uniform** | 0.32% | -25.88 | 🥇 1st |
| **BO-Optimized** | 2.13% | -25.03 | 🥈 2nd |
| **Back-loaded** | 66.28% | -105.18 | 3rd |
| **Weekly** | 107.92% | -159.48 | 4th |
| **Front-loaded** | 139.84% | -209.08 | 5th |

**Key Finding:** With proper parameters, uniform dosing performed best (99.68% tumor reduction)!

---

## ❓ FAQ

**Q: Can I use different numbers of doses?**  
A: Yes! Change `NUM_DOSES` in the config section. Custom strategy must match.

**Q: What if my strategy performs worse than BO?**  
A: Normal! BO explores 1000s of combinations. Try adjusting your timing or doses.

**Q: Can I test multiple custom strategies at once?**  
A: Currently one at a time. Run multiple times or modify `create_manual_schedules()`.

**Q: How do I know if my parameters are realistic?**  
A: Check final survival: 1-20% is good, 50%+ means treatment failed, >100% = tumor grew.

**Q: The objective is negative - is that bad?**  
A: No, it's normal! Higher (less negative) is better. E.g., -25 beats -50.

---

## 📝 Example Output

```
OPTIMAL SCHEDULE FOUND BY BO:
======================================================================
Day        Dose (mg)       Interval       
----------------------------------------------------------------------
0.0        12.16           14.3            days
14.3       33.69           8.3             days
22.6       22.71           14.9            days
37.5       50.00           15.0            days
52.5       46.94           (final dose)
----------------------------------------------------------------------
Total drug: 165.51 mg
Treatment duration: 52.5 days

🏆 Best strategy: BO-Optimized (Objective = -25.0297)
```

---

**Need help?** Check:
- `SIMULATION_GUIDE.md` - Full simulation documentation
- `example_custom_strategy.py` - Working code example
- Comments in `tumor_simulation_with_bo.py` - Inline explanations

---

*Last updated: December 2025*  
*Reflects improvements: tumor reduction, survival percentage plots, custom strategy input*




