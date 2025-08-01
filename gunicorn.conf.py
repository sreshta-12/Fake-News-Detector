#!/bin/bash
# Gunicorn configuration file

# Basic Configuration
bind = "0.0.0.0:8080"                   
workers = 4                             
worker_class = "uvicorn.workers.UvicornWorker"  
keepalive = 120                         
timeout = 120                          

# Logging Configuration
accesslog = "access.log"                
errorlog = "error.log"                  
loglevel = "info"                       

# Restart Configuration
max_requests = 1000                     
max_requests_jitter = 50                

# Process Name
proc_name = "fact_checker_api"          

# Preload App
preload_app = True                      
