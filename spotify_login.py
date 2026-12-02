"""One-time Spotify login for Easy Downloader. Saves credentials.json next to server.pyw."""
import getpass
from pathlib import Path
from librespot.core import Session

cred = Path(__file__).resolve().parent / "credentials.json"
conf = Session.Configuration.Builder().set_stored_credential_file(str(cred)).build()
user = input("Spotify username/email: ")
pw = getpass.getpass("Spotify password: ")
Session.Builder(conf).user_pass(user, pw).create()
print("Saved:", cred)
