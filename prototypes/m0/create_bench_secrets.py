from base64 import b64encode
from pathlib import Path
from secrets import token_bytes, token_urlsafe


secrets_file = Path(__file__).with_name("secrets.yaml")
try:
    with secrets_file.open("x", encoding="utf-8") as output:
        output.write(f'm0_ap_password: "{token_urlsafe(18)}"\n')
        output.write(f'm0_api_key: "{b64encode(token_bytes(32)).decode("ascii")}"\n')
except FileExistsError:
    print("Using the existing local secrets.yaml.")
else:
    print("Created local secrets.yaml for this bench configuration.")
