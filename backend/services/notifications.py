import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from flask import current_app


def send_email(subject, html_body, to_email, attachments=None):
    smtp_host = current_app.config.get("SMTP_HOST")
    smtp_port = current_app.config.get("SMTP_PORT")
    smtp_username = current_app.config.get("SMTP_USERNAME")
    smtp_password = current_app.config.get("SMTP_PASSWORD")
    use_tls = current_app.config.get("SMTP_USE_TLS", True)
    mail_from = current_app.config.get("MAIL_FROM", "hms-no-reply@example.com")

    if not smtp_host or not to_email:
        return False, "SMTP not configured or recipient missing"

    if attachments:
        message = MIMEMultipart()
        message.attach(MIMEText(html_body, "html", "utf-8"))
        for attachment in attachments:
            file_path = attachment.get("path") if isinstance(attachment, dict) else None
            if not file_path:
                continue
            try:
                with open(file_path, "rb") as f:
                    part = MIMEApplication(f.read(), _subtype="octet-stream")
                filename = attachment.get("filename") or file_path.split("/")[-1].split("\\")[-1]
                part.add_header("Content-Disposition", "attachment", filename=filename)
                message.attach(part)
            except Exception:
                continue
    else:
        message = MIMEText(html_body, "html", "utf-8")

    message["Subject"] = subject
    message["From"] = mail_from
    message["To"] = to_email

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            if use_tls:
                server.starttls()
            if smtp_username and smtp_password:
                server.login(smtp_username, smtp_password)
            server.sendmail(mail_from, [to_email], message.as_string())
        return True, None
    except Exception as exc:
        return False, str(exc)
