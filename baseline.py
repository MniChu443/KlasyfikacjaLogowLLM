import re
from klasyfikator import classify
from schema import LogClassification

SEVERITY = {
    "failed_password": "low",
    "invalid_user": "low",
    "auth_failure": "medium",
    "break_in_attempt": "high",
    "disconnect": "info",
    "no_identification": "medium",
    "login_success": "info",
    "other": "info",
}

IP_PATTERNS = [r"from (\d+\.\d+\.\d+\.\d+)", r"rhost=(\S+)", r"\[(\d+\.\d+\.\d+\.\d+)\]", r"by (\d+\.\d+\.\d+\.\d+)"]        # lista regexów, każdy z jedną grupą ()
USER_PATTERNS = [r"[Ii]nvalid user (\S+)", r"user=(\S+)", r"for user (\S+)", r"for (\S+) from"]      # KOLEJNOŚĆ ma znaczenie

def first_match(patterns, msg):
    for pat in patterns:
        m = re.search(pat, msg)
        if m:
            return m.group(1)
    return None

def baseline(line):
    msg = line.split(": ", 1)[-1]                      # to samo cięcie co w make_sample.py
    event = classify(msg)
    return LogClassification(
        event_type=event,
        severity=SEVERITY[event],
        ip=first_match(IP_PATTERNS, msg),
        username=first_match(USER_PATTERNS, msg),
        reasoning="regex",
    )

if __name__ == "__main__":
    print(baseline("Dec 10 09:12:06 LabSZ sshd[24473]: pam_unix(sshd:auth): authentication failure; logname= uid=0 euid=0 tty=ssh ruser= rhost=103.99.0.122"))