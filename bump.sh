#!/bin/bash

echo "Bump version"
python bump_version.py

echo "Commit and push"
git add .
git commit -m "Bump version"
git push