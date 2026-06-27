import paramiko
import io
from bson import ObjectId
from datetime import datetime
from app.db.mongo_service import MongoService


class VMService:

    def __init__(self):
        self.db = MongoService()

    # ─────────────────────────────────────────
    # SAVE VM CREDENTIALS FOR A USER
    # ─────────────────────────────────────────
    def save_vm_credentials(self, user_id: str, vm_host: str, vm_user: str,
                             vm_key: str = None, vm_password: str = None,
                             vm_port: int = 22, label: str = None) -> str:
        if not vm_key and not vm_password:
            raise ValueError("Either vm_key (pem content) or vm_password is required.")

        doc = {
            "user_id":     user_id,
            "vm_host":     vm_host,
            "vm_user":     vm_user,
            "vm_port":     vm_port,
            "vm_key":      vm_key,
            "vm_password": vm_password,
            "label":       label or vm_host,
            "created_at":  datetime.utcnow(),
        }

        result = self.db.vm_credentials.insert_one(doc)
        return str(result.inserted_id)

    # ─────────────────────────────────────────
    # GET ALL VMs FOR A USER
    # ─────────────────────────────────────────
    def get_user_vms(self, user_id: str) -> list:
        vms = self.db.vm_credentials.find({"user_id": user_id})
        result = []
        for vm in vms:
            result.append({
                "vm_id":      str(vm["_id"]),
                "label":      vm.get("label"),
                "vm_host":    vm["vm_host"],
                "vm_user":    vm["vm_user"],
                "vm_port":    vm.get("vm_port", 22),
                "has_key":    bool(vm.get("vm_key")),
                "created_at": vm["created_at"].isoformat(),
            })
        return result

    # ─────────────────────────────────────────
    # DELETE A VM
    # ─────────────────────────────────────────
    def delete_vm(self, user_id: str, vm_id: str) -> bool:
        result = self.db.vm_credentials.delete_one({
            "_id":     ObjectId(vm_id),
            "user_id": user_id
        })
        return result.deleted_count > 0

    # ─────────────────────────────────────────
    # EXECUTE SCRIPT ON VM
    # ─────────────────────────────────────────
    def execute_on_vm(self, user_id: str, vm_id: str,
                      script: str, interpreter: str = "bash") -> dict:
        cred = self.db.vm_credentials.find_one({
            "_id":     ObjectId(vm_id),
            "user_id": user_id
        })

        if not cred:
            raise ValueError("VM not found or access denied.")

        return self._ssh_execute(
            script      = script,
            vm_host     = cred["vm_host"],
            vm_user     = cred["vm_user"],
            vm_port     = cred.get("vm_port", 22),
            vm_key      = cred.get("vm_key"),
            vm_password = cred.get("vm_password"),
            interpreter = interpreter,
        )

    # ─────────────────────────────────────────
    # PING A SAVED VM
    # ─────────────────────────────────────────
    def ping_vm(self, user_id: str, vm_id: str) -> dict:
        cred = self.db.vm_credentials.find_one({
            "_id":     ObjectId(vm_id),
            "user_id": user_id
        })

        if not cred:
            raise ValueError("VM not found or access denied.")

        return self._ssh_execute(
            script      = "echo pong",
            vm_host     = cred["vm_host"],
            vm_user     = cred["vm_user"],
            vm_port     = cred.get("vm_port", 22),
            vm_key      = cred.get("vm_key"),
            vm_password = cred.get("vm_password"),
        )

    # ─────────────────────────────────────────
    # INTERNAL: SSH EXECUTION
    # ─────────────────────────────────────────
    def _ssh_execute(self, script: str, vm_host: str, vm_user: str,
                     vm_port: int = 22, vm_key: str = None,
                     vm_password: str = None, interpreter: str = "bash") -> dict:

        client = None
        try:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            connect_kwargs = {
                "hostname": vm_host,
                "port":     vm_port,
                "username": vm_user,
                "timeout":  30,
            }

            if vm_key:
                key_file    = io.StringIO(vm_key)
                private_key = paramiko.RSAKey.from_private_key(key_file)
                connect_kwargs["pkey"] = private_key
            elif vm_password:
                connect_kwargs["password"] = vm_password

            client.connect(**connect_kwargs)

            remote_path = f"/tmp/_exec_{id(script)}.tmp"
            safe_script = script.replace("\\", "\\\\").replace("'", "\\'")
            command = (
                f"printf '%s' $'{safe_script}' > {remote_path} && "
                f"{interpreter} {remote_path}; "
                f"EXIT_CODE=$?; rm -f {remote_path}; exit $EXIT_CODE"
            )

            _, stdout, stderr = client.exec_command(command, timeout=60)
            exit_code = stdout.channel.recv_exit_status()

            return {
                "stdout":    stdout.read().decode("utf-8"),
                "stderr":    stderr.read().decode("utf-8"),
                "exit_code": exit_code,
            }

        except Exception as e:
            return {"stdout": "", "stderr": str(e), "exit_code": -1}

        finally:
            if client:
                client.close()


    def execute_document_scripts_on_vm(
        self,
        user_id: str,
        vm_id: str,
        document_id: str,
        scripts: list,
        interpreter: str = "bash",
        schedule_id: str = None,
    ) -> dict:
        cred = self.db.vm_credentials.find_one({
            "_id":     ObjectId(vm_id),
            "user_id": user_id
        })

        if not cred:
            raise ValueError("VM not found or access denied.")

        ssh_kwargs = {
            "vm_host":     cred["vm_host"],
            "vm_user":     cred["vm_user"],
            "vm_port":     cred.get("vm_port", 22),
            "vm_key":      cred.get("vm_key"),
            "vm_password": cred.get("vm_password"),
            "interpreter": interpreter,
        }

        total_scripts       = len(scripts)
        audit_passed        = 0
        audit_failed        = 0
        remediation_ran     = 0
        remediation_passed  = 0
        remediation_failed  = 0
        results             = []

        task_key = f"vm_scan_{vm_id}_{document_id}"
        self.db.task_controls.update_one(
            {"_id": task_key},
            {"$set": {"cancel_requested": False}},
            upsert=True
        )

        for script_obj in scripts:
            
            # Check for cancellation
            ctrl = self.db.task_controls.find_one({"_id": task_key})
            if ctrl and ctrl.get("cancel_requested"):
                # Break the loop, the remaining scripts won't be processed,
                # but the final_result will be saved for what we have so far.
                break
                
            script_id = script_obj.get("script_id")
            title     = script_obj.get("title", "Untitled")
            audit     = (script_obj.get("audit") or "").strip()
            remediation = (script_obj.get("remediation") or "").strip()

            entry = {
                "script_id":   script_id,
                "title":       title,
                "audit":       None,
                "remediation": None,
            }

            # ── Step 1: Run audit ──────────────────────────────────────────────
            if not audit:
                entry["audit"] = {"skipped": True, "reason": "No audit script"}
                results.append(entry)
                continue

            audit_result = self._ssh_execute(script=audit, **ssh_kwargs)
            audit_passed_flag = "PASS" in audit_result["stdout"].upper()


            entry["audit"] = {
                "skipped":   False,
                "stdout":    audit_result["stdout"],
                "stderr":    audit_result["stderr"],
                "exit_code": audit_result["exit_code"],
                "passed":    audit_passed_flag,
            }

            if audit_passed_flag:
                audit_passed += 1
                # Audit passed — no remediation needed
                results.append(entry)
                continue

            # ── Step 2: Audit failed → run remediation ─────────────────────────
            audit_failed += 1

            if not remediation:
                entry["remediation"] = {"skipped": True, "reason": "No remediation script"}
                results.append(entry)
                continue

            remediation_ran += 1
            rem_result = self._ssh_execute(script=remediation, **ssh_kwargs)
            rem_passed_flag = rem_result["exit_code"] == 0

            entry["remediation"] = {
                "skipped":   False,
                "stdout":    rem_result["stdout"],
                "stderr":    rem_result["stderr"],
                "exit_code": rem_result["exit_code"],
                "passed":    rem_passed_flag,
            }

            if rem_passed_flag:
                remediation_passed += 1
            else:
                remediation_failed += 1

            results.append(entry)

        final_result = {
            "summary": {
                "total_scripts":      total_scripts,
                "audit_passed":       audit_passed,
                "audit_failed":       audit_failed,
                "remediation_ran":    remediation_ran,
                "remediation_passed": remediation_passed,
                "remediation_failed": remediation_failed,
            },
            "results": results,
        }

        # Save scan log
        log_doc = {
            "user_id": user_id,
            "vm_id": vm_id,
            "document_id": document_id,
            "schedule_id": schedule_id,
            "created_at": datetime.utcnow(),
            "summary": final_result["summary"],
            "results": final_result["results"],
        }
        self.db.vm_scan_logs.insert_one(log_doc)
        return final_result

    # ─────────────────────────────────────────
    # GET VM SCAN LOGS
    # ─────────────────────────────────────────
    def get_vm_scan_logs(self, user_id: str, vm_id: str = None) -> list:
        query = {"user_id": user_id}
        if vm_id:
            query["vm_id"] = vm_id

        # Sort by most recent first
        logs_cursor = self.db.vm_scan_logs.find(query).sort("created_at", -1)
        
        # Pre-fetch VMs for fast lookup
        vms = self.db.vm_credentials.find({"user_id": user_id})
        vm_map = {str(vm["_id"]): vm for vm in vms}

        logs = []
        for log in logs_cursor:
            v_id = log["vm_id"]
            vm_info = vm_map.get(v_id, {})
            logs.append({
                "log_id": str(log["_id"]),
                "vm_id": v_id,
                "vm_label": vm_info.get("label", "Unknown VM"),
                "vm_host": vm_info.get("vm_host", "Unknown Host"),
                "vm_user": vm_info.get("vm_user", "Unknown User"),
                "document_id": log.get("document_id"),
                "schedule_id": log.get("schedule_id"),
                "created_at": log["created_at"].isoformat() if isinstance(log.get("created_at"), datetime) else log.get("created_at"),
                "summary": log.get("summary", {}),
                "results": log.get("results", []),
            })
            
        return logs