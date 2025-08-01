#!/bin/bash

# Install required dependencies
# pip install fastapi uvicorn gunicorn

# Start the server
echo "Starting the Fake News Detection API server..."
gunicorn -c gunicorn.conf.py api:app
