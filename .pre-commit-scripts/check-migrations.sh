#!/bin/bash
# Check for missing Django migrations

# Check if Django is available and all dependencies are installed
if ! python manage.py check --deploy 2>/dev/null 1>&2; then
    echo "Skipping: Django environment incomplete (run inside Docker or install all dependencies)"
    exit 0
fi

# Run the migration check
python manage.py makemigrations --check --dry-run --no-input
