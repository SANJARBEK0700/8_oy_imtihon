import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.tasks.celery_app import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)


def _send_email(to_email: str, subject: str, body: str):
    if not settings.MAIL_USERNAME or not settings.MAIL_PASSWORD:
        logger.warning("Email sozlamalari yo'q, email yuborilmadi")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.MAIL_FROM
    msg["To"] = to_email
    msg.attach(MIMEText(body, "html"))

    with smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT) as server:
        server.starttls()
        server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
        server.sendmail(settings.MAIL_FROM, to_email, msg.as_string())


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_apply_notification_email(self, user_email: str, user_name: str, vacancy_title: str):
    try:
        subject = f"Arizangiz qabul qilindi — {vacancy_title}"
        body = f"""
        <html><body>
        <h2>Salom, {user_name}!</h2>
        <p>Siz <strong>{vacancy_title}</strong> vakansiyasiga muvaffaqiyatli ariza topshirdingiz.</p>
        <p>HR mutaxassisi arizangizni ko'rib chiqadi va siz bilan bog'lanadi.</p>
        <br>
        <p>Hurmat bilan,<br><strong>Jobify jamoasi</strong></p>
        </body></html>
        """
        _send_email(user_email, subject, body)
        logger.info(f"Apply email yuborildi: {user_email}")
    except Exception as exc:
        logger.error(f"Email yuborishda xato: {exc}")
        raise self.retry(exc=exc)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_status_update_email(self, user_email: str, user_name: str, vacancy_title: str, new_status: str):
    try:
        status_labels = {
            "reviewed": "Ko'rib chiqilmoqda",
            "accepted": "Qabul qilindi ✅",
            "rejected": "Rad etildi ❌",
        }
        label = status_labels.get(new_status, new_status)
        subject = f"Ariza holati yangilandi — {vacancy_title}"
        body = f"""
        <html><body>
        <h2>Salom, {user_name}!</h2>
        <p><strong>{vacancy_title}</strong> vakansiyasiga arizangiz holati: <strong>{label}</strong></p>
        <br>
        <p>Hurmat bilan,<br><strong>Jobify jamoasi</strong></p>
        </body></html>
        """
        _send_email(user_email, subject, body)
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task
def send_welcome_email(user_email: str, user_name: str):
    subject = "Jobify platformasiga xush kelibsiz!"
    body = f"""
    <html><body>
    <h2>Assalomu alaykum, {user_name}!</h2>
    <p>Jobify platformasiga muvaffaqiyatli ro'yxatdan o'tdingiz.</p>
    <p>Endi ish qidirish va vakansiyalarga ariza topshirishingiz mumkin.</p>
    <br>
    <p>Hurmat bilan,<br><strong>Jobify jamoasi</strong></p>
    </body></html>
    """
    _send_email(user_email, subject, body)
