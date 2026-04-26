from flask import current_app, url_for
from flask_mail import Message
from ..extensions import mail


def send_email(to: str, subject: str, html_body: str):
    """Send email via Flask-Mail. Logs and skips if not configured."""
    if not current_app.config.get('MAIL_PASSWORD'):
        current_app.logger.info(
            f'[Email skipped – MAIL_PASSWORD not set] To:{to} Subject:{subject}'
        )
        return
    try:
        msg = Message(subject=subject, recipients=[to], html=html_body)
        mail.send(msg)
    except Exception as exc:
        current_app.logger.error(f'Email error: {exc}')


def build_email(title: str, body_html: str,
                cta_text: str = '', cta_url: str = '') -> str:
    cta = (
        f'<p style="text-align:center">'
        f'<a href="{cta_url}" style="display:inline-block;padding:12px 28px;'
        f'background:#b8860b;color:#fff;border-radius:8px;text-decoration:none;'
        f'font-weight:600">{cta_text}</a></p>'
    ) if cta_text else ''
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:560px;margin:0 auto;
                background:#fff;border:1px solid #ddd;border-radius:12px;overflow:hidden">
      <div style="background:#8B4513;padding:20px;text-align:center">
        <h2 style="color:#fff;margin:0;font-size:1.1rem">
          🎓 Muni University Arua — Clearance System
        </h2>
      </div>
      <div style="padding:24px">
        <h3 style="color:#0d2137">{title}</h3>
        {body_html}{cta}
      </div>
      <div style="background:#f5f5f5;padding:12px;text-align:center;
                  font-size:11px;color:#999">
        Muni University Arua &nbsp;·&nbsp; P.O. Box 725, Arua, Uganda
        &nbsp;·&nbsp; info@muni.ac.ug
      </div>
    </div>"""
