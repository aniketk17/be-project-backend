import re
import subprocess
import tempfile
import os, shutil

class ScriptSanitizer:

    def sanitize(self, script: str) -> str:
        script = self._remove_markdown(script)
        script = self._normalize_line_endings(script)
        script = self._strip_whitespace(script)
        script = self._ensure_shebang(script)
        script = self._remove_dangerous_commands(script)
        script = self._remove_service_restart(script)
        script = self._normalize_grep_patterns(script)
        script = self._simplify_sshd_checks(script)
        script = self._normalize_sshd_parameters(script)

        # self._validate_bash_syntax(script)

        return script.strip() + "\n"

    def sanitize_from_search_response(self, response: dict) -> dict:

        audit_script = response.get("audit", "")
        remediation_script = response.get("remediation", "")

        return {
            "title": response.get("title"),
            "description": response.get("description"),
            "impact": response.get("impact"),
            "audit": self.sanitize(audit_script),
            "remediation": self.sanitize(remediation_script)
        }

    # ---------- Helpers ----------

    def _remove_markdown(self, script: str) -> str:
        script = re.sub(r"```bash", "", script)
        script = re.sub(r"```", "", script)
        return script

    def _normalize_line_endings(self, script: str) -> str:
        return script.replace("\r\n", "\n")

    def _strip_whitespace(self, script: str) -> str:
        lines = script.split("\n")
        cleaned = [line.strip() for line in lines if line.strip()]
        return "\n".join(cleaned)

    def _ensure_shebang(self, script: str) -> str:
        lines = script.split("\n")

        if not lines or not lines[0].startswith("#!"):
            lines.insert(0, "#!/bin/bash")

        return "\n".join(lines)

    def _remove_dangerous_commands(self, script: str) -> str:

        dangerous_patterns = [
            r"rm\s+-rf\s+/",
            r"mkfs",
            r"shutdown",
            r"reboot"
        ]

        lines = script.split("\n")
        safe_lines = []

        for line in lines:
            if any(re.search(p, line) for p in dangerous_patterns):
                continue
            safe_lines.append(line)

        return "\n".join(safe_lines)

    def _remove_service_restart(self, script: str) -> str:
        """
        Containers usually do not support service restart commands
        """
        script = re.sub(r"service\s+\w+\s+restart", "", script)
        script = re.sub(r"systemctl\s+\w+", "", script)
        return script

    def _normalize_grep_patterns(self, script: str) -> str:
        """
        sshd -T outputs lowercase values
        """

        def lower_match(match):
            return f"grep {match.group(1).lower()}"

        return re.sub(r"grep\s+([A-Za-z]+)", lower_match, script)

    def _simplify_sshd_checks(self, script: str):
        """
        Convert complex sshd logic into a simple PASS/FAIL pattern
        """

        match = re.search(r"grep\s+([a-zA-Z]+)", script)

        if "sshd -T" in script and match:
            param = match.group(1).lower()

            return f"""#!/bin/bash
if sshd -T | grep -iq "{param} no"; then
    echo "PASS"
else
    echo "FAIL"
fi
"""

        return script
    
    def _normalize_sshd_parameters(self, script: str) -> str:
        """
        Convert sshd parameters inside quotes to lowercase
        Example:
        "PermitRootLogin no" -> "permitrootlogin no"
        """

        def lower_match(match):
            return f'"{match.group(1).lower()} {match.group(2)}"'

        return re.sub(r'"([A-Za-z]+)\s+(yes|no)"', lower_match, script)
    


    def _validate_bash_syntax(self, script: str):

        bash_path = shutil.which("bash")

        if not bash_path:
            return

        with tempfile.NamedTemporaryFile(mode="w", suffix=".sh", delete=False) as tmp:
            tmp.write(script)
            tmp_path = tmp.name

        result = subprocess.run(
            [bash_path, "-n", tmp_path],
            capture_output=True,
            text=True
        )

        os.remove(tmp_path)

        if result.returncode != 0:
            raise ValueError(f"Bash syntax error:\n{result.stderr}")

if __name__ == "__main__":

    scriptSanitizer = ScriptSanitizer()

    search_response = {
        "audit": "\n#!/bin/bash\nif sshd -T | grep -iq \"banner /etc/issue.net\"; then\n  echo \"PASS\"\nelse\n  echo \"FAIL\"\nfi\n",
        "description": "The Banner parameter specifies a file whose contents must be sent to the remote user before authentication is permitted. By default, no banner is displayed.",
        "impact": "Severity: High, Impact: Warning messages inform users who are attempting to login to the system of their legal status regarding the system and must include the name of the organization that owns the system and any monitoring policies that are in place.",
        "remediation": "\n#!/bin/bash\necho \"Banner /etc/issue.net\" >> /etc/ssh/sshd_config\nservice sshd restart\n",
        "title": "Ensure SSH warning banner is configured"
    }

    output = scriptSanitizer.sanitize_from_search_response(search_response)

    with open("sanitized_scripts.txt", "w") as f:
        f.write(f"Title: {output['title']}\n\n")

        f.write("=== SANITIZED AUDIT SCRIPT ===\n")
        f.write(output["sanitized_audit"])
        f.write("\n\n")

        f.write("=== SANITIZED REMEDIATION SCRIPT ===\n")
        f.write(output["sanitized_remediation"])
        f.write("\n")

    print("Scripts saved to sanitized_scripts.txt")