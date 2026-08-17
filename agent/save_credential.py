import argparse
import getpass
from credential_store import save_credential

p = argparse.ArgumentParser(description="Store VPN credential in OS credential store.")
p.add_argument("--service", default="vpn-agent-poc")
p.add_argument("--key", default="office-vpn")
p.add_argument("--username", required=True)
args = p.parse_args()

password = getpass.getpass("AD/VPN password: ")
save_credential(args.service, args.key, args.username, password)
print("Credential saved to the operating system credential store.")
