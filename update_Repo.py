import requests
import json
import re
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

# JSON data
data = {
    "headings": [
        " 20 | P a g e 1.1.1.1 Ensure mounting of cramfs filesystems is disabled (Automated)",
        " 22 | P a g e 1.1.1.2 Ensure mounting of freevxfs filesystems is disabled (Automated)",
        " 24 | P a g e 1.1.1.3 Ensure mounting of jffs2 filesystems is disabled (Automated)",
        " 26 | P a g e 1.1.1.4 Ensure mounting of hfs filesystems is disabled (Automated)",
        " 28 | P a g e 1.1.1.5 Ensure mounting of hfsplus filesystems is disabled (Automated)",
        " 30 | P a g e 1.1.1.6 Ensure mounting of squashfs filesystems is disabled (Automated)",
        " 32 | P a g e 1.1.1.7 Ensure mounting of udf filesystems is disabled (Automated)",
        " 34 | P a g e 1.1.2 Ensure /tmp is configured (Automated)",
        " 36 | P a g e 1.1.3 Ensure nodev option set on /tmp partition (Automated)",
        " 37 | P a g e 1.1.4 Ensure nosuid option set on /tmp partition (Automated)",
        " 38 | P a g e 1.1.5 Ensure noexec option set on /tmp partition (Automated)",
        " 39 | P a g e 1.1.6 Ensure separate partition exists for /var (Automated)",
        " 41 | P a g e 1.1.7 Ensure separate partition exists for /var/tmp (Automated)",
        " 43 | P a g e 1.1.8 Ensure nodev option set on /var/tmp partition (Automated)",
        " 44 | P a g e 1.1.9 Ensure nosuid option set on /var/tmp partition (Automated)",
        " 45 | P a g e 1.1.10 Ensure noexec option set on /var/tmp partition (Automated)",
        " 46 | P a g e 1.1.11 Ensure separate partition exists for /var/log (Automated)",
        " 48 | P a g e 1.1.12 Ensure separate partition exists for /var/log/audit (Automated)",
        " 50 | P a g e 1.1.13 Ensure separate partition exists for /home (Automated)",
        " 52 | P a g e 1.1.14 Ensure nodev option set on /home partition (Automated)",
        " 53 | P a g e 1.1.15 Ensure nodev option set on /dev/shm partition (Automated)",
        " 54 | P a g e 1.1.16 Ensure nosuid option set on /dev/shm partition (Automated)",
        " 55 | P a g e 1.1.17 Ensure noexec option set on /dev/shm partition (Automated)",
        " 56 | P a g e 1.1.18 Ensure nodev option set on removable media partitions (Manual)",
        " 57 | P a g e 1.1.19 Ensure nosuid option set on removable media partitions (Manual)",
        " 58 | P a g e 1.1.20 Ensure noexec option set on removable media partitions (Manual)",
        " 59 | P a g e 1.1.21 Ensure sticky bit is set on all world -writable directories (Automated)",
        " 61 | P a g e 1.1.22 Disable Automounting (Automated)",
        " 63 | P a g e 1.1.23 Disable USB Storage (Automated)",
        " 66 | P a g e 1.2.1 Ensure package manager repositories are configured (Manual)",
        " 67 | P a g e 1.2.2 Ensure gpgcheck is globally activated (Automated)",
        " 69 | P a g e 1.2.3 Ensure GPG keys are configured (Manual)",
        " 71 | P a g e 1.3.1 Ensure AIDE is installed (Automated)",
        " 73 | P a g e 1.3.2 Ensure filesystem integrity is regularly checked (Automated)",
        " 76 | P a g e 1.4.1 Ensure permissions on bootloader config are configured (Automated)",
        " 78 | P a g e 1.4.2 Ensure bootloader password is set (Automated)",
        " 80 | P a g e 1.4.3 Ensure authentication required for single user mode (Automated)",
        " 81 | P a g e 1.4.4 Ensure interactive boot is not enabled (Automated)",
        " 83 | P a g e 1.5.1 Ensure core dumps are restricted (Automated)",
        " 85 | P a g e 1.5.2 Ensure XD/NX support is enabled (Manual)",
        " 87 | P a g e 1.5.3 Ensure address space layout randomization (ASLR) is enabled (Automated)",
        " 89 | P a g e 1.5.4 Ensure prelink is disabled (Automated)",
        " 92 | P a g e 1.6.1.1 Ensure SELinux is installed (Automated)",
        " 93 | P a g e 1.6.1.2 Ensure SELinux is not disabled in bootloader configuration (Automated)",
        " 95 | P a g e 1.6.1.3 Ensure SELinux policy is configured (Automated)",
        " 97 | P a g e 1.6.1.4 Ensure the SELinux mode is enforcing or permissive (Automated)",
        " 99 | P a g e 1.6.1.5 Ensure the SELinux mode is enforcing (Automated)",
        " 101  | P a g e 1.6.1.6 Ensure no unconfined daemons exist (Automated)",
        " 102  | P a g e 1.6.1.7 Ensure SETroubleshoot is not installed (Automated)",
        " 103  | P a g e 1.6.1.8 Ensure the MCS Translation Service (mcstrans) is not installed (Automated)",
        " 105  | P a g e 1.7.1 Ensure message of the day is configured properly (Automated)",
        " 107  | P a g e 1.7.2 Ensure local login warning banner is configured properly (Automated)",
        " 109  | P a g e 1.7.3 Ensure remote login warning banner is configured properly (Automated)",
        " 111  | P a g e 1.7.4 Ensure permissions on /etc/motd are configured (Automated)",
        " 112  | P a g e 1.7.5 Ensure permissions on /etc/issue are configured (Automated)",
        " 113  | P a g e 1.7.6 Ensure permissions on /etc/issue.net are configured (Automated)",
        " 115  | P a g e 1.8.1 Ensure GNOME Display Manager is removed (Manual)",
        " 116  | P a g e 1.8.2 Ensure GDM login banner is configured (Automated)",
        " 118  | P a g e 1.8.3 Ensure last logged in user display is disabled (Automated)",
        " 120  | P a g e 1.8.4 Ensure XDCMP is not enabled (Automated)",
        " 122  | P a g e 1.9 Ensure updates, patches, and additional security software are installed (Manual)",
        " 126  | P a g e 2.1.1 Ensure chargen services are not enabled (Automated)",
        " 127  | P a g e 2.1.2 Ensure daytime services are not enabled (Automated)",
        " 128  | P a g e 2.1.3 Ensure discard services are not enabled (Automated)",
        " 129  | P a g e 2.1.4 Ensure echo services are not enabled (Automated)",
        " 130  | P a g e 2.1.5 Ensure time services are not enabled (Automated)",
        " 131  | P a g e 2.1.6 Ensure rsh server is not enabled (Automated)",
        " 133  | P a g e 2.1.7 Ensure talk server is not enabled (Automated)",
        " 134  | P a g e 2.1.8 Ensure tftp server is not enabled (Automated)",
        " 135  | P a g e 2.1.9 Ensure rsync service is not enabled (Automated)",
        " 136  | P a g e 2.1.10 Ensure xinetd is not enabled (Automated)",
        " 139  | P a g e 2.2.1.1 Ensure time synchronization is in use (Manual)",
        " 141  | P a g e 2.2.1.2 Ensure chrony is configured (Automated)",
        " 143  | P a g e 2.2.1.3 Ensure ntp is configured (Automated)",
        " 145  | P a g e 2.2.2 Ensure X11 Server components are not installed (Automated)",
        " 146  | P a g e 2.2.3 Ensure Avahi Server is not installed (Automated)",
        " 147  | P a g e 2.2.4 Ensure CUPS is not installed (Automated)",
        " 149  | P a g e 2.2.5 Ensure DHCP Server is not installed (Automated)",
        " 150  | P a g e 2.2.6 Ensure LDAP server is not installed (Automated)",
        " 151  | P a g e 2.2.7 Ensure DNS Server is not installed (Automated)",
        " 152  | P a g e 2.2.8 Ensure FTP Server is not installed (Automated)",
        " 153  | P a g e 2.2.9 Ensure HTTP server is not installed (Automated)",
        " 154  | P a g e 2.2.10 Ensure IMAP and POP3 server is not installed (Automated)",
        " 155  | P a g e 2.2.11 Ensure Samba is not installed (Automated)",
        " 156  | P a g e 2.2.12 Ensure HTTP Proxy Server is not installed (Automated)",
        " 157  | P a g e 2.2.13 Ensure net -snmp is not installed (Automated)",
        " 159  | P a g e 2.2.14 Ensure NIS server is not installed (Automated)",
        " 161  | P a g e 2.2.15 Ensure telnet -server is not installed (Automated)",
        " 162  | P a g e 2.2.16 Ensure nfs -utils is not installed or the nfs -server service is disabled (Automated)",
        " 164  | P a g e 2.2.17 Ensure rpcbind is not installed or the rpcbind service is disabled (Automated)",
        " 166  | P a g e 2.2.18 Ensure mail transfer agent is configured for local -only mode (Automated)",
        " 169  | P a g e 2.3.1 Ensure NIS Client is not installed (Automated)",
        " 171  | P a g e 2.3.2 Ensure rsh client is not installed (Automated)",
        " 173  | P a g e 2.3.3 Ensure talk client is not installed (Automated)",
        " 174  | P a g e 2.3.4 Ensure telnet client is not installed (Automated)",
        " 176  | P a g e 2.3.5 Ensure LDAP client is not installed (Automated)",
        " 179  | P a g e 3.1.1 Disable IPv6 (Manual)",
        " 182  | P a g e 3.1.2 Ensure wireless interfaces are disabled (Manual)",
        " 185  | P a g e 3.2.1 Ensure IP forwarding is disabled (Automated)",
        " 187  | P a g e 3.2.2 Ensure packet redirect sending is disabled (Automated)",
        " 190  | P a g e 3.3.1 Ensure source routed packets are not accepted (Automated)",
        " 194  | P a g e 3.3.2 Ensure ICMP redirects are not accepted (Automated)",
        " 197  | P a g e 3.3.3 Ensure secure ICMP redirects are not accepted (Automated)",
        " 199  | P a g e 3.3.4 Ensure suspicious packets are logged (Automated)",
        " 201  | P a g e 3.3.5 Ensure broadcast ICMP requests are ignored (Automated)",
        " 203  | P a g e 3.3.6 Ensure bogus ICMP responses are ignored (Automated)",
        " 205  | P a g e 3.3.7 Ensure Reverse Path Filtering is enabled (Automated)",
        " 207  | P a g e 3.3.8 Ensure TCP SYN Cookies is enabled (Automated)",
        " 209  | P a g e 3.3.9 Ensure IPv6 router advertisements are not accepted (Automated)",
        " 212  | P a g e 3.4.1 Ensure TCP Wrappers is installed (Automated)",
        " 214  | P a g e 3.4.2 Ensure /etc/hosts.allow is configured (Automated)",
        " 215  | P a g e 3.4.3 Ensure /etc/hosts.deny is configured (Automated)",
        " 216  | P a g e 3.4.4 Ensure permissions on /etc/hosts.allow are configured (Automated)",
        " 217  | P a g e 3.4.5 Ensure permissions on /etc/hosts.deny are configured (Automated)",
        " 219  | P a g e 3.5.1 Ensure DCCP is disabled (Manual)",
        " 221  | P a g e 3.5.2 Ensure SCTP is disabled (Automated)",
        " 223  | P a g e 3.5.3 Ensure RDS is disabled (Automated)",
        " 224  | P a g e 3.5.4 Ensure TIPC is disabled (Automated)",
        " 227  | P a g e 3.6.1.1 Ensure iptables is installed (Automated)",
        " 229  | P a g e 3.6.2.1 Ensure IPv4 default deny firewall policy (Automated)",
        " 230  | P a g e 3.6.2.2 Ensure IPv4 loopback traffic is configured (Automated)",
        " 232  | P a g e 3.6.2.3 Ensure IPv4 outbound and established connections are configured (Manual)",
        " 234  | P a g e 3.6.2.4 Ensure IPv4 firewall rules exist for all open ports (Manual)",
        " 237  | P a g e 3.6.3.1 Ensure IPv6 default deny firewall policy (Automated)",
        " 239  | P a g e 3.6.3.2 Ensure IPv6 loopback traffic is configured (Automated)",
        " 241  | P a g e 3.6.3.3 Ensure IPv6 outbound and established connections are configured (Manual)",
        " 243  | P a g e 3.6.3.4 Ensure IPv6 firewall rules exist for all open ports (Manual)",
        " 249  | P a g e 4.1.1.1 Ensure auditd is installed (Automated)",
        " 250  | P a g e 4.1.1.2 Ensure augenrules is enabled (Automated)",
        " 252  | P a g e 4.1.1.3 Ensure auditd service is enabled (Automated)",
        " 253  | P a g e 4.1.1.4 Ensure auditing for processes that start prior to auditd is enabled (Automated)",
        " 256  | P a g e 4.1.2.1 Ensure audit log storage size is configured (Automated)",
        " 258  | P a g e 4.1.2.2 Ensure audit logs are not automatically deleted (Automated)",
        " 259  | P a g e 4.1.2.3 Ensure system is disabled when audit logs are full (Automated)",
        " 261  | P a g e 4.1.2.4 Ensure audit_backlog_limit is sufficient (Automated)",
        " 263  | P a g e 4.1.3 Ensure events that modify date and time information are collected (Automated)",
        " 265  | P a g e 4.1.4 Ensure events that modify user/group information are collected (Automated)",
        " 267  | P a g e 4.1.5 Ensure events that modify the system's network environment are collected (Automated)",
        " 270  | P a g e 4.1.6 Ensure events that modify the system's Mandatory Access Controls are collected (Automated)",
        " 272  | P a g e 4.1.7 Ensure login and logout events are collected (Automated)",
        " 274  | P a g e 4.1.8 Ensure session initiation information is collected (Automated)",
        " 276  | P a g e 4.1.9 Ensure discretionary access control permission modification events are collected (Automated)",
        " 280  | P a g e 4.1.10 Ensure unsuccessful unauthorized file access attempts are collected (Automated)",
        " 283  | P a g e 4.1.11 Ensure use of privileged commands is collected (Automated)",
        " 285  | P a g e 4.1.12 Ensure successful file system mounts are collected (Automated)",
        " 288  | P a g e 4.1.13 Ensure file deletion events by users are collected (Automated)",
        " 291  | P a g e 4.1.14 Ensure changes to system administration scope (sudoers) is collected (Automated)",
        " 293  | P a g e 4.1.15 Ensure system administrator command executions (sudo) are collected (Automated)",
        " 296  | P a g e 4.1.16 Ensure kernel module loading and unloading is collected (Automated)",
        " 299  | P a g e 4.1.17 Ensure the audit configuration is immutable (Automated)",
        " 303  | P a g e 4.2.1.1 Ensure rsyslog is installed (Automated)",
        " 304  | P a g e 4.2.1.2 Ensure rsyslog Service is enabled (Automated)",
        " 305  | P a g e 4.2.1.3 Ensure logging is configured (Manual)",
        " 307  | P a g e 4.2.1.4 Ensure rsyslog default file permissions configured (Automated)",
        " 309  | P a g e 4.2.1.5 Ensure rsyslog is configured to send logs to a remote log host (Automated)",
        " 311  | P a g e 4.2.1.6 Ensure remote rsyslog messages are only accepted on designated log hosts. (Manual)",
        " 313  | P a g e 4.2.2 Ensure permissions on all logfiles are configured (Automated)",
        " 314  | P a g e 4.2.3 Ensure logrotate is configured (Manual)",
        " 318  | P a g e 5.1.1 Ensure cron daemon is enabled (Automated)",
        " 319  | P a g e 5.1.2 Ensure permissions on /etc/crontab are configured (Automated)",
        " 321  | P a g e 5.1.3 Ensure permissions on /etc/cron.hourly are configured (Automated)",
        " 323  | P a g e 5.1.4 Ensure permissions on /etc/cron.daily are configured (Automated)",
        " 325  | P a g e 5.1.5 Ensure permissions on /etc/cron.weekly are configured (Automated)",
        " 327  | P a g e 5.1.6 Ensure permissions on /etc/cron.monthly are configured (Automated)",
        " 329  | P a g e 5.1.7 Ensure permissions on /etc/cron.d are configured (Automated)",
        " 331  | P a g e 5.1.8 Ensure cron is restricted to authorized users (Automated)",
        " 333  | P a g e 5.1.9 Ensure at is restricted to authorized users (Automated)",
        " 336  | P a g e 5.2.1 Ensure sudo is installed (Automated)",
        " 338  | P a g e 5.2.2 Ensure sudo commands use pty (Automated)",
        " 340  | P a g e 5.2.3 Ensure sudo log file exists (Automated)",
        " 343  | P a g e 5.3.1 Ensure permissions on /etc/ssh/sshd_config are configured (Automated)",
        " 345  | P a g e 5.3.2 Ensure permissions on SSH private host key files are configured (Automated)",
        " 347  | P a g e 5.3.3 Ensure permissions on SSH public host key files are configured (Automated)",
        " 349  | P a g e 5.3.4 Ensure SSH Protocol is set to 2 (Automated)",
        " 351  | P a g e 5.3.5 Ensure SSH access is limited (Automated)",
        " 353  | P a g e 5.3.6 Ensure SSH LogLevel is appropriate (Automated)",
        " 355  | P a g e 5.3.7 Ensure SSH X11 forwarding is disabled (Automated)",
        " 357  | P a g e 5.3.8 Ensure SSH MaxAuthTries is set to 4 or less (Automated)",
        " 359  | P a g e 5.3.9 Ensure SSH IgnoreRhosts is enabled (Automated)",
        " 361  | P a g e 5.3.10 Ensure SSH HostbasedAuthentication is disabled (Automated)",
        " 363  | P a g e 5.3.11 Ensure SSH root login is disabled (Automated)",
        " 365  | P a g e 5.3.12 Ensure SSH PermitEmptyPasswords is disabled (Automated)",
        " 367  | P a g e 5.3.13 Ensure SSH PermitUserEnvironment is disabled (Automated)",
        " 369  | P a g e 5.3.14 Ensure only strong Ciphers are used (Automated)",
        " 372  | P a g e 5.3.15 Ensure only strong MAC algorithms are used (Automated)",
        " 375  | P a g e 5.3.16 Ensure only strong Key Exchange algorithms are used (Automated)",
        " 377  | P a g e 5.3.17 Ensure SSH Idle Timeout Interval is configured (Automated)",
        " 380  | P a g e 5.3.18 Ensure SSH LoginGraceTime is set to one minute or less (Automated)",
        " 382  | P a g e 5.3.19 Ensure SSH warning banner is configured (Automated)",
        " 383  | P a g e 5.3.20 Ensure SSH PAM is enabled (Automated)",
        " 385  | P a g e 5.3.21 Ensure SSH AllowTcpForwarding is disabled (Automated)",
        " 387  | P a g e 5.3.22 Ensure SSH MaxStartups is configured (Automated)",
        " 389  | P a g e 5.3.23 Ensure SSH MaxSessions is limited (Automated)",
        " 392  | P a g e 5.4.1 Ensure password creation requirements are configured (Automated)",
        " 394  | P a g e 5.4.2 Ensure lockout for failed password attempts is configured (Automated)",
        " 396  | P a g e 5.4.3 Ensure password reuse is limited (Automated)",
        " 398  | P a g e 5.4.4 Ensure password hashing algorithm is SHA -512 (Automated)",
        " 402  | P a g e 5.5.1.1 Ensure password expiration is 365 days or less (Automated)",
        " 404  | P a g e 5.5.1.2 Ensure minimum days between password changes is configured (Automated)",
        " 406  | P a g e 5.5.1.3 Ensure password expiration warning days is 7 or more (Automated)",
        " 408  | P a g e 5.5.1.4 Ensure inactive password lock is 30 days or less (Automated)",
        " 410  | P a g e 5.5.1.5 Ensure all users last password change date is in the past (Automated)",
        " 411  | P a g e 5.5.2 Ensure system accounts are secured (Automated)",
        " 413  | P a g e 5.5.3 Ensure default group for the root account is GID 0 (Automated)",
        " 414  | P a g e 5.5.4 Ensure default user shell timeout is configured (Automated)",
        " 417  | P a g e 5.5.5 Ensure default user umask is configured (Automated)",
        " 420  | P a g e 5.6 Ensure root login is restricted to system console (Manual)",
        " 421  | P a g e 5.7 Ensure access to the su command is restricted (Automated)",
        " 425  | P a g e 6.1.1 Audit system file permissions (Manual)",
        " 427  | P a g e 6.1.2 Ensure permissions on /etc/passwd are configured (Automated)",
        " 428  | P a g e 6.1.3 Ensure permissions on /etc/passwd - are configured (Automated)",
        " 429  | P a g e 6.1.4 Ensure permissions on /etc/group are configured (Automated)",
        " 430  | P a g e 6.1.5 Ensure permissions on /etc/group - are configured (Automated)",
        " 431  | P a g e 6.1.6 Ensure permissions on /etc/shadow are configured (Automated)",
        " 432  | P a g e 6.1.7 Ensure permissions on /etc/shadow - are configured (Automated)",
        " 433  | P a g e 6.1.8 Ensure permissions on /etc/gshadow are configured (Automated)",
        " 434  | P a g e 6.1.9 Ensure permissions on /etc/gshadow - are configured (Automated)",
        " 435  | P a g e 6.1.10 Ensure no world writable files exist (Automated)",
        " 437  | P a g e 6.1.11 Ensure no unowned files or directories exist (Automated)",
        " 438  | P a g e 6.1.12 Ensure no ungrouped files or directories exist (Automated)",
        " 439  | P a g e 6.1.13 Audit SUID executables (Manual)",
        " 441  | P a g e 6.1.14 Audit SGID executables (Manual)",
        " 444  | P a g e 6.2.1 Ensure accounts in /etc/passwd use shadowed passwords (Automated)",
        " 446  | P a g e 6.2.2 Ensure /etc/shadow password fields are not empty (Automated)",
        " 447  | P a g e 6.2.3 Ensure no legacy \"+\" entries exist in /etc/passwd (Automated)",
        " 448  | P a g e 6.2.4 Ensure no legacy \"+\" entries exist in /etc/shadow (Automated)",
        " 449  | P a g e 6.2.5 Ensure no legacy \"+\" entries exist in /etc/group (Automated)",
        " 450  | P a g e 6.2.6 Ensure root is the only UID 0 account (Automated)",
        " 451  | P a g e 6.2.7 Ensure root PATH Integrity (Automated)",
        " 453  | P a g e 6.2.8 Ensure all users' home directories exist (Automated)",
        " 455  | P a g e 6.2.9 Ensure users own their home directories (Automated)",
        " 457  | P a g e 6.2.10 Ensure users' home directories permissions are 750 or more restrictive (Automated)",
        " 459  | P a g e 6.2.11 Ensure users' dot files are not group or world writable (Automated)",
        " 461  | P a g e 6.2.12 Ensure no users have .forward files (Automated)",
        " 463  | P a g e 6.2.13 Ensure no users have .netrc files (Automated)",
        " 466  | P a g e 6.2.14 Ensure no users have .rhosts files (Automated)",
        " 468  | P a g e 6.2.15 Ensure all groups in /etc/passwd exist in /etc/group (Automated)",
        " 469  | P a g e 6.2.16 Ensure no duplicate UIDs exist (Automated)",
        " 470  | P a g e 6.2.17 Ensure no duplicate GIDs exist (Automated)",
        " 471  | P a g e 6.2.18 Ensure no duplicate user names exist (Automated)",
        " 472  | P a g e 6.2.19 Ensure no duplicate group names exist (Automated)",
        " 473  | P a g e 6.2.20 Ensure shadow group is empty (Automated)"
    ]
}


# Extract title after "General" using regex
def extract_title(heading):
    match = re.search(r'General\s+(.*)', heading, re.IGNORECASE)
    return match.group(1).strip() if match else None

# Function to send POST request
def send_post_request(title):
    url = 'http://localhost:5000/search'  # Replace with actual API endpoint
    payload = {
        "user_id": "centOS",
        "message": title
    }
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        response = requests.post(url, headers=headers, data=json.dumps(payload))
        response.raise_for_status()  # Raise an exception for bad responses (4XX, 5XX)
        
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred for title: {title} - {http_err}")
        return {"error": str(http_err)}
    except Exception as err:
        print(f"Other error occurred for title: {title} - {err}")
        return {"error": str(err)}

# Insert/Update in MongoDB
def upsert_into_mongodb(data, title):
    # Escape logic for MongoDB
    data_escaped = json.loads(json.dumps(data, ensure_ascii=False))
    # Perform upsert operation (update if exists, insert if new)
    collection.update_one(
        {"title": title},
        {"$set": data_escaped},
        upsert=True
    )

# Process each heading
for heading in data['headings']:
    title = heading
    if title:
        print(f"Processing title: {title}")
        api_response = send_post_request(title)
        if api_response and "error" not in api_response:
            upsert_into_mongodb(api_response, title)
        else:
            # If there's an error, upsert error message against the title
            error_data = {
                "title": title,
                "error": api_response.get("error", "Unknown error")
            }
            upsert_into_mongodb(error_data, title)

print("Processing completed.")
