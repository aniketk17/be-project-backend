import re


class ScriptSanitizer:

    def sanitize(self, script: str) -> str:
        lines = script.strip().split("\n")
        sanitized_lines = []

        # Ensure shebang exists
        if lines and not lines[0].startswith("#!"):
            sanitized_lines.append("#!/bin/bash")

        for line in lines:

            line = line.strip()

            if not line:
                continue

            # Fix sed patterns for configs
            sed_pattern = re.search(r"sed\s+-i\s+'s/([A-Za-z0-9_]+)\.\*/\1", line)
            if sed_pattern:
                setting = sed_pattern.group(1)
                line = line.replace(
                    f"s/{setting}.*",
                    f"s/^#*{setting}.*"
                )

            # Replace service restart with universal restart
            if "service sshd restart" in line:
                line = (
                    "systemctl restart sshd 2>/dev/null "
                    "|| service sshd restart 2>/dev/null "
                    "|| /usr/sbin/sshd"
                )

            sanitized_lines.append(line)

        return "\n".join(sanitized_lines)

    # Developer testing utility
    def sanitize_from_search_response(self, search_response: dict) -> dict:
        """
        Extract audit and remediation scripts from search API response
        and return sanitized versions.
        """

        audit_script = search_response.get("audit", "")
        remediation_script = search_response.get("remediation", "")

        sanitized_audit = self.sanitize(audit_script)
        sanitized_remediation = self.sanitize(remediation_script)

        return {
            "title": search_response.get("title"),
            "sanitized_audit": sanitized_audit,
            "sanitized_remediation": sanitized_remediation
        }
    
if __name__ == "__main__":
    scriptSanitizer = ScriptSanitizer()
    search_response = {
  "audit": "\n        sshd -T | grep PermitRootLogin\n        if [ \"$?\" -ne 0 ]; then\n            echo 'FAIL'\n        else\n            if [ \"$(sshd -T | grep PermitRootLogin | cut -d' ' -f3)\" == \"no\" ]; then\n                echo 'PASS'\n            else\n                echo 'FAIL'\n            fi\n        fi\n    ",
  "description": "Disallowing root logins over SSH requires system admins to authenticate using their own individual account, then escalating to root via sudo or su. This in turn limits opportunity for non-repudiation and provides a clear audit trail in the event of a security incident",
  "impact": "High",
  "remediation": "\n        sed -i 's/PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config\n        service ssh restart\n    ",
  "title": "Ensure SSH root login is disabled"
}
    output = scriptSanitizer.sanitize_from_search_response(search_response)
    print(output)

    with open("sanitized_scripts.txt", "w") as f:
        f.write(f"Title: {output['title']}\n\n")
        
        f.write("=== SANITIZED AUDIT SCRIPT ===\n")
        f.write(output["sanitized_audit"])
        f.write("\n\n")

        f.write("=== SANITIZED REMEDIATION SCRIPT ===\n")
        f.write(output["sanitized_remediation"])
        f.write("\n")