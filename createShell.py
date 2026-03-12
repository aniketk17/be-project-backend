import os
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from urllib.parse import quote_plus

# MongoDB configuration
username = "tejas"
password = "Tejas@123"
escaped_username = quote_plus(username)
escaped_password = quote_plus(password)

# MongoDB URI and Client
mongo_uri = f"mongodb+srv://{escaped_username}:{escaped_password}@cluster0.pcxhy.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
client = MongoClient(mongo_uri)

db = client['Linux_Security']
collection = db['centOS']

# Create directories for audit and remediation files
audit_dir = "audit_files"
remedy_dir = "remedy_files"

os.makedirs(audit_dir, exist_ok=True)
os.makedirs(remedy_dir, exist_ok=True)

# Function to save content to a .sh file
def save_to_file(directory, filename, content):
    filepath = os.path.join(directory, f"{filename}.sh")
    with open(filepath, 'w') as file:
        file.write(content)
    print(f"Saved: {filepath}")

# Function to remove enclosing backticks (```bash) if present
def clean_bash_script(content):
    if content.startswith("```bash") and (content.endswith("```") or content.endswith("```\n")):
        content = content[7:-3].strip()  # Remove the ```bash and ``` markers
    return content

# Generate bash script with error handling
def generate_bash_script(content, title, script_type):
    if content:
        content = clean_bash_script(content)  # Clean the script
        return content
    else:
        # Return bash script to echo an error
        return f'#!/bin/bash\necho "Error: No {script_type} script available for {title}"\n'

# Retrieve documents from MongoDB and save audit/remedy files with error handling
for document in collection.find():
    title = document.get("title", "untitled").replace(" ", "_").replace("/", "_").replace("(", "").replace(")", "")
    
    # Handle audit file
    audit_content = document.get("audit")
    audit_script = generate_bash_script(audit_content, title, "audit")
    save_to_file(audit_dir, title, audit_script)
    
    # Handle remediation file
    remediation_content = document.get("remediation")
    remediation_script = generate_bash_script(remediation_content, title, "remediation")
    save_to_file(remedy_dir, title, remediation_script)

print("Audit and remediation files saved successfully.")
