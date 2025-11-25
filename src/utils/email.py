import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from ..core.Config import settings


class EmailService:
    @staticmethod
    def send_block_notification(email: str, block_id: str, reason: str):
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            print(f"Email would be sent to {email}: Block ID {block_id}")
            return

        subject = "Account Blocked - Mini Bank"

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #d32f2f; color: white; padding: 20px; text-align: center; }}
                .content {{ background-color: #f9f9f9; padding: 30px; border: 1px solid #ddd; }}
                .block-id {{ background-color: #fff; padding: 15px; border-left: 4px solid #d32f2f; margin: 20px 0; }}
                .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
                .button {{ display: inline-block; padding: 10px 20px; background-color: #1976d2; color: white; text-decoration: none; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Account Blocked</h1>
                </div>
                <div class="content">
                    <p>Dear user,</p>
                    <p>Your account has been temporarily blocked.</p>

                    <div class="block-id">
                        <strong>Case ID:</strong> {block_id}
                    </div>

                    <p><strong>Reason:</strong></p>
                    <p>{reason}</p>

                    <p>If you believe this is a mistake or would like to appeal, please contact our support team with your Case ID.</p>

                    <p style="text-align: center; margin-top: 30px;">
                        <a href="#" class="button">Contact Support</a>
                    </p>
                </div>
                <div class="footer">
                    <p>Mini Bank &copy; 2025. All rights reserved.</p>
                    <p>This is an automated message. Please do not reply to this email.</p>
                </div>
            </div>
        </body>
        </html>
        """

        try:
            msg = MIMEMultipart('alternative')
            msg['From'] = settings.SMTP_FROM
            msg['To'] = email
            msg['Subject'] = subject

            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)

            print(f"Block notification sent to {email}")
        except Exception as e:
            print(f"Failed to send email: {e}")

    @staticmethod
    def send_unblock_notification(email: str, block_id: str):
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            print(f"Email would be sent to {email}: Unblocked (Case {block_id})")
            return

        subject = "Account Unblocked - Mini Bank"

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #4caf50; color: white; padding: 20px; text-align: center; }}
                .content {{ background-color: #f9f9f9; padding: 30px; border: 1px solid #ddd; }}
                .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Account Unblocked</h1>
                </div>
                <div class="content">
                    <p>Dear user,</p>
                    <p>Good news! Your account has been unblocked and you can now access all services.</p>
                    <p><strong>Case ID:</strong> {block_id}</p>
                    <p>Thank you for your patience.</p>
                </div>
                <div class="footer">
                    <p>Mini Bank &copy; 2025. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """

        try:
            msg = MIMEMultipart('alternative')
            msg['From'] = settings.SMTP_FROM
            msg['To'] = email
            msg['Subject'] = subject

            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)

            print(f"Unblock notification sent to {email}")
        except Exception as e:
            print(f"Failed to send email: {e}")
