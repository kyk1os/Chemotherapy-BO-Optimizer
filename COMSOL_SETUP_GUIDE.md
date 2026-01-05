# COMSOL Integration Setup Guide

This guide explains how to connect your COMSOL tumor model to the Bayesian Optimization framework.

## 📋 Overview of the Complete Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│ STEP 1: Python Bayesian Optimization                           │
│  • Gryffin algorithm suggests parameters to try                │
│  • Parameters: drug doses, timing between doses                │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│ STEP 2: Python → COMSOL Interface                              │
│  • Converts BO parameters to COMSOL format                     │
│  • Sends data via: LiveLink / File / Server API                │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│ STEP 3: COMSOL Model Execution                                 │
│  • Loads your tumor model (.mph file)                          │
│  • Sets drug doses and timing parameters                       │
│  • Runs physics-based simulation                               │
│  • Computes tumor cell population over time                    │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│ STEP 4: COMSOL → Python Results                                │
│  • Extracts: time points, tumor cell counts                    │
│  • Returns data to Python                                      │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│ STEP 5: Bayesian Optimization Update                           │
│  • Evaluates treatment efficacy                                │
│  • Updates BO surrogate model                                  │
│  • Suggests next parameters to try                             │
│  • Repeat from STEP 2 until convergence                        │
└─────────────────────────────────────────────────────────────────┘
```

## 🎯 Your Question: "Is this the right procedure?"

**YES!** Your understanding is correct. Here's what happens:

1. **You write Python code** ✅ (Already done!)
   - Bayesian optimization logic
   - Parameter space definition
   - Objective function

2. **You use a tool to connect Python ↔ COMSOL** ✅ (We just created this!)
   - `comsol_interface.py` handles the connection
   - Supports multiple connection methods

3. **COMSOL runs and outputs results** ✅
   - Your existing model simulates tumor response
   - Returns data to Python for optimization

## 🔧 Three Ways to Connect

### Method 1: LiveLink for Python (Most Direct)
**Best for:** Real-time interaction, fastest iterations

```python
# In run_optimization_with_comsol.py, set:
METHOD = 'livelink'
```

**Requirements:**
- COMSOL LiveLink for Python license
- Install: `pip install mph`
- COMSOL must be running

**Pros:** Fastest, most elegant, no file I/O
**Cons:** Requires additional license

---

### Method 2: File-Based Communication (Most Compatible)
**Best for:** When you don't have LiveLink, most reliable

```python
# In run_optimization_with_comsol.py, set:
METHOD = 'file'
```

**How it works:**
1. Python writes `input_XXXXX.json` with parameters
2. COMSOL batch script reads file, runs simulation
3. COMSOL writes `output_XXXXX.json` with results
4. Python reads results

**Requirements:**
- COMSOL installation (any license)
- Batch processing script (Java or MATLAB)

**Pros:** No extra licenses, very reliable
**Cons:** Slower due to file I/O

---

### Method 3: COMSOL Server API (For Remote Access)
**Best for:** Running COMSOL on a different machine

```python
# In run_optimization_with_comsol.py, set:
METHOD = 'server'
```

**Requirements:**
- COMSOL Server running
- Network access to server

**Pros:** Can use remote computing resources
**Cons:** Requires COMSOL Server setup

---

## 📝 Setup Instructions

### Option A: Using LiveLink (Recommended if available)

**Step 1:** Install mph package
```bash
pip install mph
```

**Step 2:** Configure your Python script
```python
# In run_optimization_with_comsol.py
MODEL_PATH = "/path/to/your/tumor_model.mph"
METHOD = 'livelink'
```

**Step 3:** Adjust parameter names in `comsol_interface.py`

Open `comsol_interface.py` and find the `_run_livelink()` method around line 90:

```python
# Change these to match YOUR model's parameter names:
self.model.parameter(f'dose_time_{i}', f'{time} [d]')
self.model.parameter(f'dose_drug1_{i}', f'{dose[0]} [mg]')
self.model.parameter(f'dose_drug2_{i}', f'{dose[1]} [mg]')
self.model.parameter(f'dose_drug3_{i}', f'{dose[2]} [mg]')
```

**Step 4:** Adjust result extraction

```python
# Change these to match YOUR model's output variable names:
times_out = self.model.evaluate('t')  # Your time variable name
tumor_cells = self.model.evaluate('N')  # Your tumor cell variable name
```

**Step 5:** Run optimization
```bash
python run_optimization_with_comsol.py
```

---

### Option B: Using File-Based Communication

**Step 1:** Configure paths
```python
# In run_optimization_with_comsol.py
MODEL_PATH = "/path/to/your/tumor_model.mph"
COMSOL_BIN = "/Applications/COMSOL56/Multiphysics/bin/comsol"  # macOS
# COMSOL_BIN = "/usr/local/comsol56/multiphysics/bin/comsol"  # Linux
# COMSOL_BIN = "C:\\Program Files\\COMSOL\\COMSOL56\\Multiphysics\\bin\\comsol.exe"  # Windows
METHOD = 'file'
```

**Step 2:** Modify COMSOL batch script

Choose either Java (`comsol_batch_script.java`) or MATLAB (`comsol_batch_script.m`).

**For Java script:**
1. Open `comsol_batch_script.java`
2. Update model path (line 30):
   ```java
   String modelFile = "tumor_model.mph";  // Your model path
   ```
3. Update parameter names (lines 60-65) to match your model
4. Update result extraction (lines 79-80) to match your model variables

**For MATLAB script:**
1. Open `comsol_batch_script.m`
2. Update model path (line 12)
3. Update parameter names (lines 37-42)
4. Update result extraction (lines 55-56)

**Step 3:** Prepare your COMSOL model

Your COMSOL model needs parameters like:
- `n_doses` (number of dosing events)
- `dose_time_0`, `dose_time_1`, ... (when doses are given)
- `dose_drug1_0`, `dose_drug2_0`, `dose_drug3_0`, ... (dose amounts)
- `total_time` (simulation duration)

**Example in COMSOL:**
1. Open your model
2. Go to Global Definitions → Parameters
3. Add parameters:
   ```
   Name            Value        Description
   n_doses         5            Number of doses
   dose_time_0     0[d]         First dose time
   dose_drug1_0    30[mg]       First dose, drug 1
   dose_drug2_0    20[mg]       First dose, drug 2
   dose_drug3_0    15[mg]       First dose, drug 3
   dose_time_1     10[d]        Second dose time
   ... (etc)
   ```

**Step 4:** Test the connection
```bash
python run_optimization_with_comsol.py
```

---

## 🔍 What Your COMSOL Model Should Output

The model should provide:
- **Time points**: Array of simulation times (e.g., 0, 1, 2, ..., 75 days)
- **Tumor cell counts**: Number of tumor cells at each time point

**Example output format:**
```json
{
  "times": [0, 1, 2, 3, ..., 75],
  "tumor_cells": [1e9, 9.5e8, 8.9e8, ..., 1.2e7],
  "success": true
}
```

---

## 🧪 Testing Your Setup

### Test 1: Check COMSOL installation
```bash
# macOS/Linux
/Applications/COMSOL56/Multiphysics/bin/comsol --version

# Windows
"C:\Program Files\COMSOL\COMSOL56\Multiphysics\bin\comsol.exe" --version
```

### Test 2: Test COMSOL interface
```bash
python comsol_interface.py
```

This will run a test simulation (may use mock data if COMSOL not fully configured).

### Test 3: Run one BO iteration
```bash
# In run_optimization_with_comsol.py, temporarily set:
NUM_ITERATIONS = 1

# Then run:
python run_optimization_with_comsol.py
```

---

## 📊 Understanding the Results

After optimization completes, you'll get:

1. **Optimal treatment schedule** (printed to console)
   - Dose amounts for each drug
   - Timing between doses

2. **Survival curve plot** (`comsol_survival_curve.png`)
   - Shows tumor cell survival rate over time
   - Lower = better efficacy

3. **Optimization history** (`comsol_optimization_history.png`)
   - Shows BO convergence
   - Helps verify optimization is working

---

## 🐛 Troubleshooting

### Problem: "COMSOL not found"
**Solution:** Set `COMSOL_BIN` to correct path in `run_optimization_with_comsol.py`

### Problem: "Parameter not found in model"
**Solution:** Check parameter names in COMSOL model match the script

### Problem: "Timeout waiting for results"
**Solution:** 
- Check COMSOL batch script for errors
- Increase timeout in `comsol_interface.py` (line 163)
- Verify model runs manually in COMSOL GUI

### Problem: "Module 'mph' not found"
**Solution:** 
```bash
pip install mph
```
or use file-based method instead

### Problem: Results look wrong
**Solution:**
1. Test your COMSOL model manually first
2. Verify result extraction in batch script
3. Check units (mg vs μg, days vs hours)

---

## 🎓 Key Concepts

### What is Bayesian Optimization doing?
BO intelligently explores the space of possible treatment schedules:
- **Exploration:** Try diverse strategies to learn the landscape
- **Exploitation:** Focus on promising regions
- **Gaussian Process:** Builds a probabilistic model of treatment efficacy
- **Acquisition Function:** Decides what to try next

### Why use COMSOL?
- **Physics-based:** Captures spatial drug diffusion, tumor geometry
- **Validated:** Your existing model is already trusted
- **Realistic:** More accurate than simple mathematical models
- **Flexible:** Can model complex multi-physics interactions

### The Marriage of BO + COMSOL
- **COMSOL:** Provides accurate evaluation of treatment strategies
- **BO:** Efficiently finds optimal strategies without exhaustive search
- **Result:** Find near-optimal treatments in 20-50 simulations instead of thousands

---

## 📚 Next Steps

1. ✅ **Test with mock data** (no COMSOL needed)
   ```bash
   python bayesian_optimizer.py  # Uses mathematical model
   ```

2. ✅ **Connect to your COMSOL model**
   - Follow setup instructions above
   - Start with 1-2 test iterations

3. ✅ **Run full optimization**
   ```bash
   python run_optimization_with_comsol.py
   ```

4. ✅ **Validate results**
   - Compare BO-optimized schedule with standard protocols
   - Verify results make biological sense
   - Consider experimental validation

5. ✅ **Iterate and refine**
   - Adjust objective function for your goals
   - Add constraints (max dose, toxicity limits)
   - Try different numbers of doses

---

## 📞 Quick Reference

| Task | File | Method |
|------|------|--------|
| Run standalone optimization | `bayesian_optimizer.py` | Mathematical model |
| Run with COMSOL | `run_optimization_with_comsol.py` | COMSOL integration |
| Configure COMSOL connection | `comsol_interface.py` | Edit parameter names |
| COMSOL batch script (Java) | `comsol_batch_script.java` | For file-based |
| COMSOL batch script (MATLAB) | `comsol_batch_script.m` | For file-based |

---

## ✅ Checklist

Before running full optimization:

- [ ] COMSOL model has parameter inputs defined
- [ ] COMSOL model outputs time and tumor cell arrays
- [ ] Batch script parameter names match model
- [ ] Batch script result extraction matches model
- [ ] Test run completes successfully
- [ ] Results are in correct units (mg, days, etc.)
- [ ] Objective function aligns with research goals

---

## 🎯 Summary

**Your procedure is correct!** The workflow is:

1. **Python BO** suggests parameters
2. **Interface layer** sends to COMSOL  
3. **COMSOL model** simulates tumor response
4. **Interface layer** returns results
5. **Python BO** updates and repeats

You now have all the code needed. Just need to:
- Configure paths for your system
- Match parameter names to your COMSOL model
- Run the optimization!

Good luck with your research! 🚀




