from tabernacleorm import connect
from tabernacleorm.query.queryset import QuerySet
from core.config import settings

# Monkey-patch para suportar QuerySet[T] em versões do Python/Biblioteca com conflito
QuerySet.__class_getitem__ = classmethod(lambda cls, item: cls)

# Inicializa o objeto de conexão
db = connect(settings.DATABASE_URL)

async def init_db():
    """
    Inicializa a conexão com o banco de dados de     forma assíncrona.
    """
    await db.connect()
    print(f"Conectado ao banco de dados: {settings.DATABASE_URL.split('://')[0]}")
