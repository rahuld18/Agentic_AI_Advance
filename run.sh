#!/bin/bash

# Topic 6: Failure Handling - Robust Startup
# This script ensures the correct environment is used to prevent 'ModuleNotFoundError'.

# 1. Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# 2. Verify virtual environment exists
if [ ! -d "venv" ]; then
    echo "Error: Virtual environment 'venv' not found. Please run 'bash venv_setup.sh' first."
    exit 1
fi

# 3. Setup PYTHONPATH so core modules are always found
export PYTHONPATH=$PYTHONPATH:.

# 4. Start the Agent
echo "Starting 'The Sentinel' in virtual environment..."
./venv/bin/python3 main.py "$@"
