# How to Connect Python to COMSOL - Step by Step Guide

## Overview

You have two Python files:
1. **`bo_dose_generator.py`** - Generates dose/timing suggestions
2. **`comsol_optimization_loop.py`** - Connects to COMSOL and runs the optimization

The connection happens in `comsol_optimization_loop.py`. Here's how it works:

---

## The Connection Process

```
Python BO → Suggests parameters → COMSOL → Runs simulation → Returns results → Python BO updates
```

### Step-by-Step:

1. **Python generates suggestions** (`bo_dose_generator.py`)
   - Example: `{'dose_0': 30, 'interval_0': 8, 'dose_1': 25, ...}`

2. **Python formats for COMSOL** (`comsol_optimization_loop.py`)
   - Converts to: `{'doses': [30, 25, ...], 'intervals': [8, 10, ...]}`

3. **Python sends to COMSOL** (3 methods available - choose one)

4. **COMSOL runs simulation** (your model)

5. **COMSOL returns results** (survival rates)

6. **Python calculates objective** and updates BO

7. **Repeat** until optimization complete

---

## Three Ways to Connect (Choose ONE)

### Method 1: LiveLink for Python ⚡ (Fastest, but requires license)

**Best if:** You have COMSOL LiveLink for Python license

**Setup:**

1. Install the mph package:
   ```bash
   pip install mph
   ```

2. Edit `comsol_optimization_loop.py`:
   ```python
   # At the bottom of the file, change:
   COMSOL_METHOD = 'livelink'
   MODEL_PATH = "/path/to/your/tumor_model.mph"  # Your COMSOL model file
   ```

3. **IMPORTANT:** Update parameter names in `comsol_optimization_loop.py` (around line 120-130):
   ```python
   # In the _run_livelink() method, change these to match YOUR COMSOL model:
   self.model.parameter(f'dose_time_{i}', f'{time}[d]')  # Your time parameter name
   self.model.parameter(f'dose_{i}', f'{dose}[mg]')      # Your dose parameter name
   
   # And change these to match YOUR model's output variables:
   times_out = self.model.evaluate('t')        # Your time variable name
   tumor_cells = self.model.evaluate('N')      # Your tumor cell variable name
   ```

4. Run:
   ```bash
   python comsol_optimization_loop.py
   ```

**How it works:** Python directly controls COMSOL through the LiveLink API. No files needed.

---

### Method 2: File-Based Communication 📁 (Most Compatible)

**Best if:** You don't have LiveLink license, or want most reliable method

**Setup:**

1. Edit `comsol_optimization_loop.py`:
   ```python
   # At the bottom of the file, change:
   COMSOL_METHOD = 'file'
   MODEL_PATH = "/path/to/your/tumor_model.mph"
   COMSOL_BIN = "/Applications/COMSOL56/Multiphysics/bin/comsol"  # macOS
   # For Linux: "/usr/local/comsol56/multiphysics/bin/comsol"
   # For Windows: "C:\\Program Files\\COMSOL\\COMSOL56\\Multiphysics\\bin\\comsol.exe"
   ```

2. **Create a COMSOL batch script** (Java or MATLAB)

   **Option A: Java Script** (create `comsol_batch_script.java`):
   ```java
   import com.comsol.model.*;
   import com.comsol.model.util.*;
   import java.io.*;
   import org.json.simple.*;
   import org.json.simple.parser.*;

   public class ComsolBatchScript {
       public static void main(String[] args) {
           try {
               // Read input JSON
               JSONParser parser = new JSONParser();
               FileReader reader = new FileReader(args[0]);
               JSONObject input = (JSONObject) parser.parse(reader);
               
               // Load model
               Model model = ModelUtil.load("tumor_model.mph");  // Your model path
               
               // Extract parameters
               JSONArray doses = (JSONArray) input.get("doses");
               JSONArray intervals = (JSONArray) input.get("intervals");
               
               // Set parameters in COMSOL
               // CHANGE THESE TO MATCH YOUR MODEL'S PARAMETER NAMES:
               double currentTime = 0;
               for (int i = 0; i < doses.size(); i++) {
                   double dose = ((Number) doses.get(i)).doubleValue();
                   model.param().set("dose_time_" + i, String.valueOf(currentTime) + "[d]");
                   model.param().set("dose_" + i, String.valueOf(dose) + "[mg]");
                   
                   if (i < intervals.size()) {
                       currentTime += ((Number) intervals.get(i)).doubleValue();
                   }
               }
               
               // Run simulation
               model.study("std1").run();  // CHANGE "std1" to your study name
               
               // Extract results
               // CHANGE THESE TO MATCH YOUR MODEL'S OUTPUT VARIABLES:
               double[] times = model.result().numerical("time").getData();
               double[] tumorCells = model.result().numerical("tumor_cells").getData();
               
               // Write output JSON
               JSONObject output = new JSONObject();
               JSONArray timesArray = new JSONArray();
               JSONArray cellsArray = new JSONArray();
               
               for (double t : times) timesArray.add(t);
               for (double c : tumorCells) cellsArray.add(c);
               
               output.put("times", timesArray);
               output.put("tumor_cells", cellsArray);
               output.put("success", true);
               
               FileWriter writer = new FileWriter(args[1]);
               writer.write(output.toJSONString());
               writer.close();
               
           } catch (Exception e) {
               e.printStackTrace();
           }
       }
   }
   ```

   **Option B: MATLAB Script** (create `comsol_batch_script.m`):
   ```matlab
   function comsol_batch_script(inputFile, outputFile)
       % Read input JSON
       inputData = jsondecode(fileread(inputFile));
       
       % Load model
       model = mphload('tumor_model.mph');  % Your model path
       
       % Extract parameters
       doses = inputData.doses;
       intervals = inputData.intervals;
       
       % Set parameters in COMSOL
       % CHANGE THESE TO MATCH YOUR MODEL'S PARAMETER NAMES:
       currentTime = 0;
       for i = 1:length(doses)
           model.param.set(sprintf('dose_time_%d', i-1), sprintf('%f[d]', currentTime));
           model.param.set(sprintf('dose_%d', i-1), sprintf('%f[mg]', doses(i)));
           
           if i <= length(intervals)
               currentTime = currentTime + intervals(i);
           end
       end
       
       % Run simulation
       model.study('std1').run();  % CHANGE 'std1' to your study name
       
       % Extract results
       % CHANGE THESE TO MATCH YOUR MODEL'S OUTPUT VARIABLES:
       times = mphglobal(model, 't');  % Your time variable
       tumorCells = mphglobal(model, 'N');  % Your tumor cell variable
       
       % Write output JSON
       output.times = times;
       output.tumor_cells = tumorCells;
       output.success = true;
       
       fid = fopen(outputFile, 'w');
       fprintf(fid, '%s', jsonencode(output));
       fclose(fid);
   end
   ```

3. **Compile/Configure the batch script:**
   - For Java: Compile with COMSOL Java API
   - For MATLAB: Make sure MATLAB can access COMSOL API

4. **Update `comsol_optimization_loop.py`** to call your batch script:
   - The file-based method already writes `input_XXXXX.json` and expects `output_XXXXX.json`
   - Your batch script should read the input file and write the output file

5. Run:
   ```bash
   python comsol_optimization_loop.py
   ```

**How it works:** 
- Python writes `comsol_temp/input_XXXXX.json` with parameters
- COMSOL batch script reads it, runs simulation, writes `comsol_temp/output_XXXXX.json`
- Python reads the output file

---

### Method 3: Mock Mode 🧪 (For Testing)

**Best if:** You want to test the Python code before connecting to COMSOL

**Setup:**

1. Edit `comsol_optimization_loop.py`:
   ```python
   COMSOL_METHOD = 'mock'  # Already set by default
   ```

2. Run:
   ```bash
   python comsol_optimization_loop.py
   ```

**How it works:** Uses a simple mathematical model instead of COMSOL. Good for testing the optimization workflow.

---

## What You Need to Do in Your COMSOL Model

### 1. Define Parameters in COMSOL

Your COMSOL model needs these parameters (in Global Definitions → Parameters):

| Parameter Name | Example Value | Description |
|---------------|---------------|-------------|
| `n_doses` | `5` | Number of dosing events |
| `dose_time_0` | `0[d]` | Time of first dose |
| `dose_0` | `30[mg]` | Amount of first dose |
| `dose_time_1` | `8[d]` | Time of second dose |
| `dose_1` | `25[mg]` | Amount of second dose |
| ... | ... | ... |
| `total_time` | `75[d]` | Total simulation time |

**OR** you can use arrays if your model supports it:
- `dose_times[]` - array of dose times
- `doses[]` - array of dose amounts

### 2. Use Parameters in Your Model

In your COMSOL model equations, reference these parameters:
- When applying drug: use `dose_0`, `dose_1`, etc. at times `dose_time_0`, `dose_time_1`, etc.
- Example: `if(t == dose_time_0, dose_0, 0)` to apply dose at specific time

### 3. Output Variables

Your model should compute and output:
- **Time array**: `t` or `time` (simulation time points)
- **Tumor cell count**: `N` or `tumor_cells` (number of tumor cells at each time)

These will be extracted by the Python code.

---

## Quick Start Checklist

- [ ] Choose connection method (LiveLink, File-based, or Mock)
- [ ] Set `COMSOL_METHOD` in `comsol_optimization_loop.py`
- [ ] Set `MODEL_PATH` to your `.mph` file
- [ ] Set `COMSOL_BIN` to COMSOL executable (if using file-based)
- [ ] Update parameter names in `_run_livelink()` or batch script to match your model
- [ ] Update output variable names to match your model
- [ ] Test with 1 iteration first: `NUM_ITERATIONS = 1`
- [ ] Run: `python comsol_optimization_loop.py`

---

## Example: What Happens During One Iteration

1. **BO suggests:**
   ```python
   {'dose_0': 30, 'interval_0': 8, 'dose_1': 25, 'interval_1': 10, ...}
   ```

2. **Python formats for COMSOL:**
   ```python
   {
     'doses': [30, 25, 20, 15, 10],
     'intervals': [8, 10, 12, 14],
     'total_time': 75
   }
   ```

3. **Python sends to COMSOL** (via LiveLink or file)

4. **COMSOL receives and sets:**
   - `dose_time_0 = 0[d]`, `dose_0 = 30[mg]`
   - `dose_time_1 = 8[d]`, `dose_1 = 25[mg]`
   - ... etc

5. **COMSOL runs simulation** (your physics model)

6. **COMSOL returns:**
   ```python
   {
     'times': [0, 1, 2, ..., 75],
     'tumor_cells': [1e9, 9.5e8, ..., 1.2e7],
     'success': True
   }
   ```

7. **Python calculates survival rates:**
   ```python
   survival_rates = (tumor_cells / tumor_cells[0]) * 100
   # [100, 95, 90, ..., 12]
   ```

8. **Python calculates objective:**
   ```python
   objective = -(final_survival + 0.3*avg_survival + ...)
   # Lower survival = better = higher objective
   ```

9. **Python updates BO** with the result

10. **Repeat** with new suggestions

---

## Troubleshooting

### "COMSOL not found"
- Check `COMSOL_BIN` path is correct
- Test: `/Applications/COMSOL56/Multiphysics/bin/comsol --version`

### "Parameter not found in model"
- Check parameter names in COMSOL match the script
- Case-sensitive! `dose_0` ≠ `Dose_0`

### "Timeout waiting for results"
- COMSOL simulation might be taking too long
- Check your model runs manually in COMSOL GUI first
- Increase timeout in code if needed

### "Module 'mph' not found"
- Install: `pip install mph`
- Or use file-based method instead

### Results look wrong
- Test your COMSOL model manually first
- Check units (mg vs μg, days vs hours)
- Verify output variable names are correct

---

## Summary

**The connection happens automatically** when you run `comsol_optimization_loop.py`. You just need to:

1. **Choose a method** (LiveLink, File-based, or Mock)
2. **Set the paths** (model path, COMSOL executable)
3. **Match parameter names** (between Python and COMSOL)
4. **Run the script**

The Python code handles all the communication - you just need to configure it for your specific COMSOL model!

