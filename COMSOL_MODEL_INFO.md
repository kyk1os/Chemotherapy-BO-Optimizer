# COMSOL Model Information Sheet

Fill this out after looking at your COMSOL model, then share it with me and I'll update all the code automatically!

---

## 1. File Paths

**COMSOL Model File:**
```
Path: _____________________________________________
Example: /Users/kyzhle/Documents/tumor_model.mph
```

**COMSOL Executable:**
```
Path: _____________________________________________
macOS example: /Applications/COMSOL56/Multiphysics/bin/comsol
Linux example: /usr/local/comsol56/multiphysics/bin/comsol
Windows example: C:\Program Files\COMSOL\COMSOL56\Multiphysics\bin\comsol.exe
```

---

## 2. Connection Method

Which method do you want to use? (check one)

- [ ] **LiveLink** (if you have the license) - Fastest
- [ ] **File-based** (most compatible) - No special license needed
- [ ] **Mock mode** (for testing first) - No COMSOL needed yet

---

## 3. COMSOL Model Parameters (Look in Global Definitions → Parameters)

**Do you already have parameters defined for drug doses and timing?**
- [ ] Yes - I have parameters set up
- [ ] No - I need help setting them up

**If YES, what are they called?**

For dose amounts:
```
Parameter name pattern: _____________________________________________
Example: dose_0, dose_1, dose_2, ...
Or: D[0], D[1], D[2], ...
Or: drug_dose_1, drug_dose_2, ...
```

For dose times:
```
Parameter name pattern: _____________________________________________
Example: dose_time_0, dose_time_1, ...
Or: t_dose[0], t_dose[1], ...
Or: dosing_day_1, dosing_day_2, ...
```

**If NO:** Don't worry, I'll help you set them up later!

---

## 4. COMSOL Model Output Variables

**What variables does your model compute?**

Time variable name:
```
Variable: _____________________________________________
Example: t
Or: time
Or: time_days
```

Tumor cell count variable name:
```
Variable: _____________________________________________
Example: N
Or: tumor_cells
Or: cell_count
Or: N_tumor
```

**Where are these variables?** (check one)
- [ ] Global variables (can access directly)
- [ ] Study results (need to extract from results)
- [ ] Post-processing (need to evaluate expression)

---

## 5. Study Name

**What is your study called in COMSOL?** (Look in Study node)
```
Study name: _____________________________________________
Default is usually: std1
Or: Study 1
Or: Parametric Study
```

---

## 6. Units

**What units does your model use?**

Time:
- [ ] Days (d)
- [ ] Hours (h)
- [ ] Other: _____________

Drug amount:
- [ ] Milligrams (mg)
- [ ] Micrograms (μg)
- [ ] Other: _____________

Tumor cells:
- [ ] Number of cells (e.g., 1e9)
- [ ] Volume (e.g., cm³)
- [ ] Other: _____________

---

## 7. Initial Tumor Size

**What is the initial tumor cell count in your model?**
```
Initial value: _____________________________________________
Example: 1e9 (1 billion cells)
Or: 1e8
```

---

## 8. Simulation Time

**How long does your simulation run?**
```
Total time: _____________ days/hours
Example: 75 days
Or: 1800 hours
```

---

## 9. Drug Type

**How many drugs does your current COMSOL model simulate?**
- [ ] 1 drug (matches our new code!)
- [ ] 3 drugs (we need to update your COMSOL model to single drug)
- [ ] Other: _____________

---

## 10. Optional: Model Description

**Brief description of what your model does:**
```
_____________________________________________
_____________________________________________
_____________________________________________

Example: "Simulates tumor growth with drug diffusion using PDE. 
Drug kills tumor cells proportional to local concentration."
```

---

## Quick Check: Can you answer these questions by looking at your model?

1. Open your COMSOL model
2. Go to **Global Definitions → Parameters** - what parameters do you see?
3. Go to **Results** - what variables can you plot? (time, tumor cells, etc.)
4. What is the **Study** node called?

---

## After You Fill This Out

Just paste or type this information and I will:
1. ✅ Update `comsol_optimization_loop.py` with correct names
2. ✅ Create/update batch scripts if needed (for file-based method)
3. ✅ Set correct paths
4. ✅ Make sure units are consistent
5. ✅ Test that everything matches

**You won't need to edit any code yourself!**

---

## Don't Have Your Model Ready Yet?

That's fine! You can:
1. Run in **Mock mode** first to test the optimization workflow
2. Fill this out later when your COMSOL model is ready
3. I'll update everything at once

---

## Example Filled Out:

```
1. File Paths:
   - Model: /Users/john/Documents/my_tumor_model.mph
   - COMSOL: /Applications/COMSOL56/Multiphysics/bin/comsol

2. Connection Method: [X] File-based

3. Parameters:
   - Dose amounts: dose_0, dose_1, dose_2, ...
   - Dose times: t_dose_0, t_dose_1, t_dose_2, ...

4. Output Variables:
   - Time: t
   - Tumor cells: N_cells

5. Study Name: std1

6. Units:
   - Time: Days
   - Drug: mg
   - Cells: Number (1e9 = 1 billion)

7. Initial tumor: 1e9 cells

8. Simulation time: 75 days

9. Drug type: 1 drug
```

Once you fill this out, I'll handle all the code updates!

