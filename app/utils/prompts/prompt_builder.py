# def get_search_api_prompts(message, model_context):
#     return f"""
#     You are a smart AI assistant responsible for structuring information from Audit documents so that they can be used to execute shell script for various operating system.

#     You have the title and the context avaliable. The context will also contain data for other titles, make sure you only consider the title given.

#     Title: {message}
    
#     Context: {model_context}
    
#     Key points while creating the json:
#      - If there is no bash script found for audit or remediation, you can use your own knowledge to provide the bash code based on the context.
#         Only include the bash script for remediation and audit.
#      - The audit and remediation scripts should be strictly made for containers inside a Ubuntu docker container hence avoid using commands like systemctl.

#     Use the above information and output json only:
#     {{
#         "title": "Topic title as provided",
#         "description": "Description as provided",
#         "impact" : "Severity and imact as provided",
#         "audit" : "executable Bash script for Auditing in a docker container. The Audit scripts should be such that if it fails, the output should be FAIL else PASS (nothing else apart from an executable script should be there)",
#         "remediation": "executable Bash script for remediation to ensure audit script passes. Avoid comments, and keep only bash script (nothing else apart from an executable script should be there)"
#     }}

#     Refer to the context but if some data is missing to provide the result, you can use your own knowledge but when it comes to audit and remedy scripts, strictly refer the provided context
    
#     """

def get_search_api_prompts(message, model_context):
    return f"""
    You are a smart AI assistant responsible for structuring information from Audit documents so that they can be used to execute shell script for various operating system..

    You have the title and the context avaliable. The context will also contain data for other titles, make sure you only consider the title given.

    Title: {message}
    
    Context: {model_context}

    SCRIPT RULES:
    1. Scripts must be directly executable inside a **centOS Docker container**.
    2. Do NOT use systemctl or service commands.
    3. Scripts must start with:
    #!/bin/bash
    4. Do NOT create temporary files.
    5. Do NOT run the same command multiple times.
    6. Use lowercase for sshd parameters because `sshd -T` outputs lowercase values.

    AUDIT SCRIPT FORMAT:

    if <check>; then
        echo "PASS"
    else
        echo "FAIL"
    fi

    The audit script must output ONLY:
    PASS
    or
    FAIL

    REMEDIATION RULES:

    1. Remediation script must only contain commands required to fix the issue.
    2. Avoid unnecessary complexity such as:
       - checking `$?`
       - nested if statements
       - repeated commands

    Preferred audit example:

    if sshd -T | grep -iq "permitrootlogin no"; then
        echo "PASS"
    else
        echo "FAIL"
    fi

    If audit or remediation scripts are missing from the context, generate them using your own knowledge but ensure they follow the above rules.

    Use the above information and return only JSON.:
    ```json
    {{
        "title": "Topic title as provided",
        "description": "Description as provided",
        "impact" : "Severity and imact as provided",
        "audit" : "executable Bash script for Auditing in a docker container. The Audit scripts should be such that if it fails, the output should be FAIL else PASS (nothing else apart from an executable script should be there)",
        "remediation": "executable Bash script for remediation to ensure audit script passes. Avoid comments, and keep only bash script (nothing else apart from an executable script should be there)"
    }}
    """



def get_chat_service_prompt(os_version, message, model_context):
    return f"""
You are an intelligent AI assistant responsible for creating a markdown formatted solution based on the provided context. 
The context includes descriptions from various audit documents related to the user's query. 
Focus on the OS version {os_version} and the specific title provided by the user. 

User Query: {message}

Answer the user query specific to the title in the best way possible. Be short and consise with your answer. Prevent Huge results, while providing all information.

Context: {model_context}

Key Considerations when generating the output:
 - Use bulletpoints, spacing and markdown to structure your answer like a readme.md file.
 - Be concise with your answer
"""