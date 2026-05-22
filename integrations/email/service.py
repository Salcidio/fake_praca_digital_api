import os
import asyncio
from jinja2 import Environment, FileSystemLoader
from core.config import settings
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Define o caminho dos templates
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")
env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))

class EmailService:
    @staticmethod
    def _render_template(template_name: str, context: dict):
        template = env.get_template(template_name)
        # Adiciona variáveis globais ao contexto
        context.update({
            "project_name": settings.PROJECT_NAME,
            "current_year": datetime.now().year,
            "suporte_url": getattr(settings, "SUPPORT_URL", "https://pracadgt.com/suporte"),
        })
        return template.render(context)

    @staticmethod
    async def send_email(to_email: str, subject: str, template_name: str, context: dict):
        """Envia um email formatado em HTML usando um template Jinja2."""
        html_content = EmailService._render_template(template_name, context)

        # Se não houver configurações de SMTP, apenas loga o conteúdo (modo dev)
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            print(f"--- MODO DESENVOLVIMENTO: Email para {to_email} ---")
            print(f"Assunto: {subject}")
            return

        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = f"{settings.EMAILS_FROM_NAME} <{settings.EMAILS_FROM_EMAIL}>"
        message["To"] = to_email

        part = MIMEText(html_content, "html")
        message.attach(part)

        try:
            print(f"[EMAIL] Tentando enviar para {to_email} via {settings.SMTP_HOST}:{settings.SMTP_PORT}")
            if settings.SMTP_PORT == 465:
                server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15)
            else:
                server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15)
                server.starttls()

            with server:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.EMAILS_FROM_EMAIL, to_email, message.as_string())
            print(f"[EMAIL] ✅ E-mail enviado com sucesso para {to_email}")
        except Exception as e:
            print(f"[EMAIL] ❌ Erro ao enviar e-mail para {to_email}: {str(e)}")

    @staticmethod
    async def send_welcome_email(to_email: str, name: str):
        await EmailService.send_email(
            to_email=to_email,
            subject=f"Bem-vindo(a) ao {settings.PROJECT_NAME}",
            template_name="welcome.html",
            context={"name": name, "action_url": "https://pracadgt.com/login"}
        )

    # ─────────────────────── Wallet Notifications ────────────────────────

    @staticmethod
    async def notify_topup_submitted(user, req):
        """Notifica o utilizador e todos os managers quando um comprovativo é submetido."""
        context = {
            "user_name": getattr(user, "full_name", user.email),
            "valor": req.valor,
            "referencia": req.referencia,
            "comprovativo_enviado": bool(req.comprovativo_url),
        }
        # Email ao utilizador
        await EmailService.send_email(
            to_email=user.email,
            subject=f"[{settings.PROJECT_NAME}] Pedido de carregamento recebido",
            template_name="wallet_topup_pending.html",
            context=context,
        )
        # Broadcast a todos os managers
        await EmailService.broadcast_to_managers(
            subject=f"[{settings.PROJECT_NAME}] Novo pedido de carregamento pendente",
            template_name="manager_alert.html",
            context={
                "titulo": "Novo Pedido de Carregamento",
                "mensagem": f"O utilizador {getattr(user, 'full_name', user.email)} submeteu um pedido de carregamento de {req.valor} AOA via comprovativo bancário.",
                "detalhes": {
                    "Utilizador": getattr(user, "full_name", user.email),
                    "Email": user.email,
                    "Valor": f"{req.valor} AOA",
                    "Método": req.metodo,
                    "ID do Pedido": str(req.id),
                },
                "action_url": getattr(settings, "ADMIN_PANEL_URL", "https://admin.pracadgt.com") + "/wallets/topups",
            },
        )

    @staticmethod
    async def notify_topup_approved(user, req):
        """Notifica o utilizador quando o carregamento é aprovado (EMIS auto ou manager)."""
        from modules.wallets.model import UserWallet
        wallet = await UserWallet.find({"id": req.wallet_id}).first()
        await EmailService.send_email(
            to_email=user.email,
            subject=f"[{settings.PROJECT_NAME}] Carteira carregada com sucesso!",
            template_name="wallet_topup_approved.html",
            context={
                "user_name": getattr(user, "full_name", user.email),
                "valor": req.valor,
                "metodo": "EMIS Angola" if req.metodo == "emis" else "Transferência Bancária",
                "referencia": req.referencia or req.emis_referencia,
                "saldo_atual": wallet.saldo if wallet else "N/D",
                "notas_admin": req.notas_admin,
            },
        )

    @staticmethod
    async def notify_topup_rejected(user, req):
        """Notifica o utilizador quando o pedido de carregamento é rejeitado."""
        await EmailService.send_email(
            to_email=user.email,
            subject=f"[{settings.PROJECT_NAME}] Pedido de carregamento não aprovado",
            template_name="wallet_topup_rejected.html",
            context={
                "user_name": getattr(user, "full_name", user.email),
                "valor": req.valor,
                "metodo": "EMIS Angola" if req.metodo == "emis" else "Transferência Bancária",
                "notas_admin": req.notas_admin,
            },
        )

    @staticmethod
    async def notify_bancada_sale(bancada_owner_email: str, bancada_nome: str, sale_data: dict):
        """Notifica o owner da bancada quando uma venda é realizada."""
        await EmailService.send_email(
            to_email=bancada_owner_email,
            subject=f"[{settings.PROJECT_NAME}] Nova venda na sua bancada!",
            template_name="bancada_sale.html",
            context={
                "bancada_nome": bancada_nome,
                **sale_data,
            },
        )

    # ─────────────────────── Manager Broadcast ───────────────────────────

    @staticmethod
    async def broadcast_to_managers(subject: str, template_name: str, context: dict):
        """
        Envia um email para TODOS os managers ativos em paralelo.
        Falhas individuais são ignoradas para não bloquear o fluxo.
        """
        try:
            from modules.managers.model import Manager
            managers = await Manager.find({"is_active": True}).all()
            if not managers:
                print("[EMAIL]  Nenhum manager ativo encontrado para broadcast.")
                return

            tasks = [
                EmailService.send_email(
                    to_email=m.email,
                    subject=subject,
                    template_name=template_name,
                    context={**context, "manager_nome": m.nome},
                )
                for m in managers
                if getattr(m, "email", None)
            ]
            await asyncio.gather(*tasks, return_exceptions=True)
            print(f"[EMAIL] ✅ Broadcast enviado para {len(tasks)} manager(s).")
        except Exception as e:
            print(f"[EMAIL] ❌ Erro no broadcast para managers: {e}")


email_service = EmailService()
