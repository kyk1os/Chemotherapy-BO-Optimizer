# 🚀 Quick Start Guide

Choose your path based on whether you have COMSOL set up:

---

## Path A: Test Immediately (5 minutes, no COMSOL needed)

Perfect for understanding how the system works.

```bash
# 1. Install Python dependencies (if not already installed)
pip install numpy scipy matplotlib

# 2. Run the standalone demo
python bayesian_optimizer.py

# 3. View the results
# You'll see plots showing:
# - Tumor survival curves for different strategies
# - Optimization convergence over iterations
```

**What you'll learn:**
- How Bayesian Optimization explores the parameter space
- How multi-drug schedules compare (MTD vs LDC vs CS vs BO-optimized)
- What the output looks like

---

## Path B: Connect Your COMSOL Model (30-60 minutes)

For real research with your physics-based tumor model.

### Step 1: Configure Paths (2 minutes)

Edit `run_optimization_with_comsol.py`:

```python
# Line 303-310, change these:
MODEL_PATH = "/path/to/your/tumor_model.mph"  # Your COMSOL model
COMSOL_BIN = "/Applications/COMSOL56/Multiphysics/bin/comsol"  # COMSOL location
METHOD = 'file'  # Start with 'file' method
NUM_DOSES = 5
NUM_ITERATIONS = 20  # Start small, increase later
```

### Step 2: Match Parameter Names (10 minutes)

Your COMSOL model needs parameters like:
- `n_doses` - number of dosing events
- `dose_time_0`, `dose_time_1`, ... - when doses occur
- `dose_drug1_0`, `dose_drug2_0`, `dose_drug3_0`, ... - dose amounts

**Check your model:**
1. Open your COMSOL model
2. Go to: **Global Definitions → Parameters**
3. Note down parameter names

**Update the code:**

Edit `comsol_interface.py`, find `_run_livelink()` method (around line 90):

```python
# Change these to YOUR parameter names:
self.model.parameter(f'dose_time_{i}', f'{time} [d]')
self.model.parameter(f'dose_drug1_{i}', f'{dose[0]} [mg]')
self.model.parameter(f'dose_drug2_{i}', f'{dose[1]} [mg]')
self.model.parameter(f'dose_drug3_{i}', f'{dose[2]} [mg]')
```

And around line 79-80:
```python
# Change these to YOUR output variable names:
times_out = self.model.evaluate('t')   # Your time variable
tumor_cells = self.model.evaluate('N') # Your tumor cell variable
```

### Step 3: Choose Connection Method

#### Option 3A: File-Based (Recommended for First Time)

**Pros:** Works with any COMSOL license
**Cons:** Need to create batch script

1. Choose script type (Java or MATLAB)
2. Edit `comsol_batch_script.java` or `comsol_batch_script.m`
3. Update model path (line 30 in Java, line 12 in MATLAB)
4. Update parameter names to match your model
5. Update result extraction to match your output variables

#### Option 3B: LiveLink (If You Have It)

**Pros:** Fastest, most elegant
**Cons:** Requires LiveLink for Python license

```bash
# Install mph package
pip install mph

# In run_optimization_with_comsol.py, set:
METHOD = 'livelink'
```

### Step 4: Test Connection (5 minutes)

```bash
# Test with just 1 iteration
python run_optimization_with_comsol.py
```

**If successful, you'll see:**
```
✅ Simulation complete
✅ Results saved
```

**If errors:**
- Check paths in config
- Verify COMSOL can be run from terminal
- Check parameter names match model
- See TROUBLESHOOTING section in COMSOL_SETUP_GUIDE.md

### Step 5: Run Full Optimization (varies)

```bash
# Run 20-50 iterations
python run_optimization_with_comsol.py
```

**Time estimates:**
- 20 iterations × ~2 min/simulation = ~40 minutes
- Can run overnight for more iterations

### Step 6: Analyze Results

Check the output files:
- `comsol_survival_curve.png` - Tumor response over time
- `comsol_optimization_history.png` - BO convergence

**Good signs:**
- Objective improves over iterations
- Converges after ~20-30 iterations
- Optimized schedule makes biological sense

---

## 📋 Pre-Flight Checklist

Before running full optimization, verify:

### For Standalone Mode
- [ ] NumPy, SciPy, Matplotlib installed
- [ ] Can run: `python bayesian_optimizer.py`

### For COMSOL Mode
- [ ] COMSOL model file exists and opens
- [ ] COMSOL executable path is correct
- [ ] Model has parameter inputs defined
- [ ] Model outputs time and tumor cell arrays
- [ ] Parameter names match in code and model
- [ ] Test run completes successfully
- [ ] Results units are correct (mg, days, not μg, hours)

---

## 🆘 Common Issues

### "Module not found: numpy"
```bash
pip install numpy scipy matplotlib
```

### "COMSOL not found"
Update `COMSOL_BIN` path in `run_optimization_with_comsol.py`

Common locations:
- macOS: `/Applications/COMSOL56/Multiphysics/bin/comsol`
- Linux: `/usr/local/comsol56/multiphysics/bin/comsol`
- Windows: `C:\Program Files\COMSOL\COMSOL56\Multiphysics\bin\comsol.exe`

### "Parameter not found in model"
Parameter names in code don't match your COMSOL model.

**Fix:**
1. Open your model in COMSOL
2. Check parameter names in Global Definitions → Parameters
3. Update code to match

### "Timeout waiting for results"
COMSOL taking too long or batch script has errors.

**Fix:**
1. Test model runs manually in COMSOL GUI first
2. Check batch script for errors
3. Increase timeout in `comsol_interface.py` (line 163)

---

## 📚 Next Steps After First Run

1. **Validate results**
   - Do optimal schedules make biological sense?
   - Compare with known effective protocols
   - Check if doses are within safe ranges

2. **Refine optimization**
   - Increase iterations (50-100 for publication)
   - Adjust parameter bounds if needed
   - Modify objective function for your goals

3. **Expand capabilities**
   - Add more drugs
   - Add toxicity constraints
   - Try different tumor types
   - Add patient-specific parameters

4. **Plan experiments**
   - Test top 3-5 schedules experimentally
   - Validate model predictions
   - Iterate based on results

---

## 🎯 Success Criteria

You'll know it's working when:

✅ **Standalone mode:**
- Generates plots without errors
- BO-optimized strategy shows improvement
- Results are reproducible

✅ **COMSOL mode:**
- Successfully connects to model
- Simulations complete without errors
- Optimization converges to reasonable schedules
- Results align with biological intuition

---

## 💡 Tips for Best Results

1. **Start small**
   - Test with 5 doses, 10-20 iterations first
   - Scale up after verifying it works

2. **Check intermediate results**
   - Monitor console output during optimization
   - Stop and debug if behavior looks wrong

3. **Save your work**
   - Results are saved automatically
   - Consider version controlling your configurations

4. **Document assumptions**
   - Note parameter sources
   - Document model limitations
   - Record objective function rationale

5. **Iterate**
   - First run rarely perfect
   - Refine based on what you learn
   - Compare multiple optimization runs

---

## 📞 File Reference

| Need | File | What to change |
|------|------|----------------|
| Test system | `bayesian_optimizer.py` | Just run it |
| Configure COMSOL | `run_optimization_with_comsol.py` | Paths, iterations |
| Match parameters | `comsol_interface.py` | Parameter names |
| Batch processing | `comsol_batch_script.java` | Model parameters |
| Detailed help | `COMSOL_SETUP_GUIDE.md` | Read it |
| Understand system | `PROJECT_SUMMARY.md` | Read it |

---

## 🚦 Choose Your Starting Point

```
┌─────────────────────────────────────────────────────────────┐
│  Just want to see it work?                                  │
│  → Run: python bayesian_optimizer.py                        │
│  → Time: 5 minutes                                          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Have COMSOL, want to use it for research?                  │
│  → Follow Path B above                                      │
│  → Time: 30-60 minutes setup + run time                     │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Want to understand the system first?                       │
│  → Read: PROJECT_SUMMARY.md                                 │
│  → Time: 15-20 minutes                                      │
└─────────────────────────────────────────────────────────────┘
```

---

**You're ready! Pick a path and start optimizing! 🚀**





