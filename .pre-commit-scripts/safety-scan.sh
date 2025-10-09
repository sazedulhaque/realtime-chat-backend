#!/bin/bash
# Safety vulnerability scan

# Check if safety is installed
if ! command -v safety &>/dev/null; then
    echo "Skipping: safety not installed (optional check)"
    exit 0
fi

# Run safety scan
safety scan --json
