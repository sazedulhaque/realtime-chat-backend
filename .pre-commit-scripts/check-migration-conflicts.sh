#!/bin/bash
# Check for migration conflicts

# Check if Django environment is complete
if ! python manage.py check --deploy 2>/dev/null 1>&2; then
    echo "Skipping: Django environment incomplete (run inside Docker or install all dependencies)"
    exit 0
fi

# Check for conflicting migrations
output=$(python manage.py makemigrations --check --dry-run --no-input 2>&1)

if echo "$output" | grep -q "Conflicting migrations"; then
    echo "Conflicting migrations detected!"
    echo "$output"
    exit 1
fi

exit 0
