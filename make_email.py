"""
make_email.py
=============
Builds the Fleet & Volumes email with live data and opens it in Outlook as a
new message (no recipient) — you review it, add recipients and send.

Run with open_email.bat (or: .venv\\Scripts\\python.exe make_email.py)
  --send : builds and SENDS it to the addresses in email_recipients.txt
           (used by send_email.bat / the Friday 14:00 scheduled task)
  --recipients <file> : other recipients file (e.g. email_recipients_monthly.txt,
           used by send_email_monthly.bat / the last-Friday-of-the-month task)
"""

import os
import sys
import warnings
from email.message import EmailMessage
from pathlib import Path

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)                      # so .streamlit/secrets.toml (API token) is found
sys.path.insert(0, str(ROOT))

from reports.email_report import build_email  # noqa: E402

OUT_DIR = ROOT / "email_output"


def _outlook_mail(subject: str, html: str, images: dict, to: str = ""):
    """Creates a classic-Outlook mail item with the charts embedded inline."""
    import win32com.client
    outlook = win32com.client.Dispatch("Outlook.Application")
    mail = outlook.CreateItem(0)  # 0 = mail item
    mail.Subject = subject
    if to:
        mail.To = to
    OUT_DIR.mkdir(exist_ok=True)
    for name, data in images.items():
        path = OUT_DIR / f"{name}.png"
        path.write_bytes(data)
        att = mail.Attachments.Add(str(path))
        # Content-ID so that <img src="cid:name"> shows the image inside the body
        att.PropertyAccessor.SetProperty(
            "http://schemas.microsoft.com/mapi/proptag/0x3712001F", name)
    mail.HTMLBody = html
    return mail


def open_in_outlook(subject: str, html: str, images: dict) -> bool:
    """New message window, no recipient (you review and send)."""
    try:
        _outlook_mail(subject, html, images).Display()
        return True
    except Exception as e:
        print(f"Outlook (COM) not available: {e}")
        return False


def send_with_outlook(subject: str, html: str, images: dict, recipients: list) -> None:
    """Sends directly (used by the Friday scheduled task)."""
    mail = _outlook_mail(subject, html, images, to="; ".join(recipients))
    mail.Send()


def read_recipients(filename: str = "email_recipients.txt") -> list:
    """Recipients file: one address per line (lines starting with # ignored)."""
    f = ROOT / filename
    if not f.exists():
        return []
    return [l.strip() for l in f.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.strip().startswith("#")]


def log(msg: str) -> None:
    from datetime import datetime
    OUT_DIR.mkdir(exist_ok=True)
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line)
    with open(OUT_DIR / "send_log.txt", "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def open_as_eml(subject: str, html: str, images: dict) -> Path:
    """Fallback (e.g. 'new' Outlook): .eml draft opened by the default mail app."""
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["To"] = ""
    msg["X-Unsent"] = "1"  # opens as a new, editable message
    msg.set_content("This email contains HTML content.")
    msg.add_alternative(html, subtype="html")
    html_part = msg.get_payload()[1]
    for name, data in images.items():
        html_part.add_related(data, maintype="image", subtype="png", cid=f"<{name}>", filename=f"{name}.png")
    OUT_DIR.mkdir(exist_ok=True)
    path = OUT_DIR / "fleet_volumes_email.eml"
    path.write_bytes(bytes(msg))
    os.startfile(path)  # Windows: opens with the default mail app
    return path


def main() -> None:
    send = "--send" in sys.argv
    url_file = ROOT / "online_url.txt"
    url = url_file.read_text(encoding="utf-8").strip() if url_file.exists() else ""

    if send:
        # optional: --recipients <file> (default email_recipients.txt)
        rfile = (sys.argv[sys.argv.index("--recipients") + 1]
                 if "--recipients" in sys.argv else "email_recipients.txt")
        recipients = read_recipients(rfile)
        if not recipients:
            log(f"ERROR: no recipient in {rfile} - nothing sent.")
            sys.exit(1)
        try:
            subject, html, images = build_email(dashboard_url=url)
            send_with_outlook(subject, html, images, recipients)
            log(f"SENT '{subject}' to {', '.join(recipients)} ({rfile})")
        except Exception as e:
            log(f"ERROR: email not sent - {e}")
            sys.exit(1)
        return

    print("Fetching data from Veslink and building the charts...")
    subject, html, images = build_email(dashboard_url=url)
    print(f"{len(images)} chart(s) generated.")
    if open_in_outlook(subject, html, images):
        print("Email opened in Outlook.")
    else:
        path = open_as_eml(subject, html, images)
        print(f"Email opened from {path}")


if __name__ == "__main__":
    main()
