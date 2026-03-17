#!/bin/bash
# AquaJyoti Flask Server Startup Script
# This runs the server with proper camera access

cd /home/aquajyoti/Desktop/aqua_jyoti

# Wait for system to fully boot
sleep 10

# Kill any existing instance
pkill -f flask_server_pi_production.py

# Start the server with logging
python3 flask_server_pi_production.py >> /home/aquajyoti/aquajyoti.log 2>&1 &

echo "AquaJyoti server started at $(date)" >> /home/aquajyoti/aquajyoti.log
