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