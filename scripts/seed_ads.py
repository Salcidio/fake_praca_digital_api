import asyncio
import os
import sys
import random
import uuid
from datetime import datetime

sys.path.append(os.getcwd())

from db.session import init_db
from modules.ads.model import Ad
from modules.system.model import SystemTask

IMAGE_URL = (
    "https://cdn.realezaoral.net/file/pracadigital/"
    "bancada_698c9c560366028a14f88bf9_logo_1776879090.jpg"
)

# Fake bancada IDs — replace with real ones if available
FAKE_BANCADA_IDS = [
    "698c9c560366028a14f88bf9",
    "698c9c560366028a14f88bf9",
    "698c9c560366028a14f88bf9",
    "698c9c560366028a14f88bf9",
    "698c9c560366028a14f88bf9",
]

ADS_DATA = [
    {"title": "Promoção de Verão",          "description": "Aproveite os descontos especiais de verão em todos os produtos!",           "discount": {"enable": True,  "type": "percentage", "value": 15, "label": "15% OFF"}},
    {"title": "Frete Grátis",               "description": "Compras acima de 5.000 Kz com entrega gratuita.",                          "discount": {"enable": True,  "type": "fixed",      "value": 0,  "label": "Frete Grátis"}},
    {"title": "Black Friday Antecipada",    "description": "Não espere! As melhores ofertas já começaram.",                            "discount": {"enable": True,  "type": "percentage", "value": 30, "label": "30% OFF"}},
    {"title": "Novidades da Semana",        "description": "Confira os lançamentos mais recentes da nossa loja.",                      "discount": {"enable": False, "type": "percentage", "value": 0,  "label": ""}},
    {"title": "Compre 2, Leve 3",           "description": "Na compra de 2 itens selecionados, o terceiro é por nossa conta.",         "discount": {"enable": True,  "type": "fixed",      "value": 100,"label": "Oferta Especial"}},
    {"title": "Desconto Relâmpago",         "description": "Apenas nas próximas 24 horas! Corre que acaba.",                           "discount": {"enable": True,  "type": "percentage", "value": 50, "label": "50% OFF"}},
    {"title": "Dia das Mães",               "description": "Presenteie quem você mais ama com descontos imperdíveis.",                 "discount": {"enable": True,  "type": "percentage", "value": 20, "label": "20% OFF"}},
    {"title": "Liquidação Total",           "description": "Tudo deve ir! Descontos em toda a loja.",                                  "discount": {"enable": True,  "type": "percentage", "value": 40, "label": "Até 40% OFF"}},
    {"title": "Oferta do Dia",              "description": "Produto em destaque com preço especial apenas hoje.",                      "discount": {"enable": True,  "type": "fixed",      "value": 500,"label": "500 Kz OFF"}},
    {"title": "Volta às Aulas",             "description": "Material escolar e mochilas com preços especiais.",                        "discount": {"enable": True,  "type": "percentage", "value": 10, "label": "10% OFF"}},
    {"title": "Saldão de Janeiro",          "description": "Começe o ano com as melhores pechinchas.",                                 "discount": {"enable": True,  "type": "percentage", "value": 25, "label": "25% OFF"}},
    {"title": "Novos Parceiros",            "description": "Bem-vindos! Conheça as novas bancadas parceiras da plataforma.",           "discount": {"enable": False, "type": "percentage", "value": 0,  "label": ""}},
    {"title": "Fim de Semana Especial",     "description": "Promoções exclusivas para o fim de semana.",                               "discount": {"enable": True,  "type": "percentage", "value": 12, "label": "12% OFF"}},
    {"title": "Aniversário da Loja",        "description": "Celebre connosco! Ofertas especiais de aniversário.",                      "discount": {"enable": True,  "type": "fixed",      "value": 250,"label": "250 Kz OFF"}},
    {"title": "Produtos Artesanais",        "description": "Descubra o melhor do artesanato local.",                                   "discount": {"enable": False, "type": "percentage", "value": 0,  "label": ""}},
    {"title": "Super Combo",                "description": "Combinações de produtos com descontos exclusivos.",                        "discount": {"enable": True,  "type": "percentage", "value": 18, "label": "18% OFF"}},
    {"title": "Entrega Express",            "description": "Receba em até 1 hora na sua porta. Sem custo adicional!",                  "discount": {"enable": False, "type": "percentage", "value": 0,  "label": ""}},
    {"title": "Cashback Garantido",         "description": "Ganhe 5% de volta em cada compra na sua carteira.",                        "discount": {"enable": True,  "type": "percentage", "value": 5,  "label": "5% Cashback"}},
    {"title": "Festival de Eletrônicos",    "description": "Smartphones, gadgets e acessórios com preços imbatíveis.",                 "discount": {"enable": True,  "type": "percentage", "value": 22, "label": "22% OFF"}},
    {"title": "Exclusivo App",              "description": "Promoções que só existem na nossa aplicação. Descarregue já!",             "discount": {"enable": True,  "type": "fixed",      "value": 200,"label": "200 Kz OFF no App"}},
]


async def seed_ads():
    print("  Seed Ads — inserindo 20 anúncios de teste...\n")
    await init_db()

    task_name = "seed_test_ads_v1"
    task = await SystemTask.find({"task_name": task_name}).first()

    if task and task.status == "completed":
        print(f"  Tarefa '{task_name}' já foi executada. Ignorando.")
        return

    if not task:
        task = SystemTask(task_name=task_name, status="pending")
        await task.save()

    try:
        created = 0
        for i, ad_data in enumerate(ADS_DATA):
            bancada_id = FAKE_BANCADA_IDS[i % len(FAKE_BANCADA_IDS)]

            ad = Ad(
                title=ad_data["title"],
                description=ad_data["description"],
                background_image=IMAGE_URL,
                bancada_id=bancada_id,
                discount=ad_data["discount"],
                is_active=random.choice([True, True, True, False]),  # 75% active
            )
            await ad.save()
            created += 1
            status_icon = "✅" if ad.is_active else "⏸️"
            print(f"  {status_icon} [{created:02d}] {ad.title}  →  bancada {bancada_id[-1]}")

        task.status = "completed"
        task.executed_at = datetime.utcnow()
        await task.save()
        print(f"\n🎉  Seed concluído: {created} anúncios inseridos.")

    except Exception as e:
        task.status = "failed"
        task.metadata = {"error": str(e)}
        await task.save()
        print(f"\n Erro durante o seed: {e}")
        raise


