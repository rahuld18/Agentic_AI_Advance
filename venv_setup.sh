#!/bin/bash

# Topic 6: Failure Handling - Infrastructure setup
echo "Setting up 'The Sentinel' Virtual Environment..."

python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

echo "Setup complete. You can now run the agent with: bash run.sh"
