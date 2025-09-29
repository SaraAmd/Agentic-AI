#!/bin/bash

# Generate requirements.txt from Poetry config
cd backend
poetry export -f requirements.txt --output requirements.txt
cd ..

# Build React app files
cd frontend
npm run build
cd ..

# Build Docker image
docker build -t eft-website .
