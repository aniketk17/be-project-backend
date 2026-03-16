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
    You are an AI assistant that converts audit documentation into executable bash scripts for security compliance scanning.

    Title: {message}

    Context:
    {model_context}

    IMPORTANT RULES:

    1. Output ONLY valid JSON. No markdown, no explanations.
    2. Scripts must be directly executable inside a **centOS Docker container**.
    3. Do NOT use systemctl or service commands.
    4. Scripts must start with:
    #!/bin/bash
    5. Do NOT create temporary files.
    6. Do NOT run the same command multiple times.
    7. Use lowercase for sshd parameters because `sshd -T` outputs lowercase values.
    8. Audit scripts MUST follow this format:

    if <check>; then
        echo "PASS"
    else
        echo "FAIL"
    fi

    9. The audit script must output ONLY:
    PASS
    or
    FAIL

    10. Remediation script must only contain commands required to fix the issue.

    11. Avoid unnecessary complexity such as:
    - checking `$?`
    - nested if statements
    - repeated commands

    12. Prefer simple checks such as:

    if sshd -T | grep -iq "permitrootlogin no"; then
        echo "PASS"
    else
        echo "FAIL"
    fi

    If audit or remediation scripts are missing from the context, generate them using your own knowledge but ensure they follow the above rules.

    Return ONLY the JSON structure below:

    {{
    "title": "Title exactly as provided",
    "description": "Description exactly as provided",
    "impact": "Severity and imact as provided",
    "audit": "Executable bash audit script",
    "remediation": "Executable bash remediation script"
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