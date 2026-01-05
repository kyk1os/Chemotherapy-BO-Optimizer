% COMSOL Batch Processing Script (MATLAB)
%
% This script reads treatment parameters from a JSON file,
% runs the tumor simulation model, and writes results back to JSON.
%
% To use this script with COMSOL LiveLink for MATLAB:
% 1. Save this as comsol_batch_script.m
% 2. Modify the parameter names to match your COMSOL model
% 3. Run in MATLAB with COMSOL LiveLink loaded

function comsol_batch_script(inputFile, outputFile, modelFile)
    % Parse inputs
    if nargin < 3
        modelFile = 'tumor_model.mph';  % CHANGE THIS to your model path
    end
    
    try
        fprintf('Reading parameters from: %s\n', inputFile);
        
        % Read input JSON
        fid = fopen(inputFile, 'r');
        raw = fread(fid, inf);
        str = char(raw');
        fclose(fid);
        inputParams = jsondecode(str);
        
        doses = inputParams.doses;
        intervals = inputParams.intervals;
        totalTime = inputParams.total_time;
        
        % Load COMSOL model
        fprintf('Loading COMSOL model: %s\n', modelFile);
        import com.comsol.model.*
        import com.comsol.model.util.*
        
        model = mphload(modelFile);
        
        % Set parameters in the model
        % IMPORTANT: Adjust these parameter names to match YOUR model!
        
        numDoses = length(doses);
        model.param.set('n_doses', num2str(numDoses));
        model.param.set('total_time', sprintf('%f[d]', totalTime));
        
        % Set dose times and amounts
        currentTime = 0;
        for i = 1:numDoses
            dose = doses{i};
            drug1 = dose(1);
            drug2 = dose(2);
            drug3 = dose(3);
            
            % Set parameters (ADJUST NAMES TO YOUR MODEL!)
            model.param.set(sprintf('dose_time_%d', i-1), sprintf('%f[d]', currentTime));
            model.param.set(sprintf('dose_drug1_%d', i-1), sprintf('%f[mg]', drug1));
            model.param.set(sprintf('dose_drug2_%d', i-1), sprintf('%f[mg]', drug2));
            model.param.set(sprintf('dose_drug3_%d', i-1), sprintf('%f[mg]', drug3));
            
            fprintf('Dose %d: Drug1=%.2f Drug2=%.2f Drug3=%.2f at t=%.2fd\n', ...
                    i-1, drug1, drug2, drug3, currentTime);
            
            % Update time
            if i <= length(intervals)
                currentTime = currentTime + intervals(i);
            end
        end
        
        % Run the simulation
        fprintf('Running simulation...\n');
        model.study('std1').run();  % CHANGE 'std1' to your study tag
        fprintf('Simulation complete!\n');
        
        % Extract results
        % ADJUST THESE TO MATCH YOUR MODEL'S VARIABLES!
        times = mphglobal(model, 't');  % time variable
        tumorCells = mphglobal(model, 'N');  % tumor cell count variable
        
        % Prepare output structure
        output = struct();
        output.times = times;
        output.tumor_cells = tumorCells;
        output.success = true;
        
        % Write output JSON
        fprintf('Writing results to: %s\n', outputFile);
        fid = fopen(outputFile, 'w');
        fprintf(fid, '%s', jsonencode(output));
        fclose(fid);
        
        fprintf('Done!\n');
        
    catch ME
        % Write error output
        fprintf('Error: %s\n', ME.message);
        
        errorOutput = struct();
        errorOutput.success = false;
        errorOutput.error = ME.message;
        
        fid = fopen(outputFile, 'w');
        fprintf(fid, '%s', jsonencode(errorOutput));
        fclose(fid);
        
        rethrow(ME);
    end
end




