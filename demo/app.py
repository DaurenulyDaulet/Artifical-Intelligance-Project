from fastapi import FastAPI, Header
from sqlalchemy import Column, Integer, MetaData, Table, create_engine, select

app = FastAPI()
engine = create_engine("postgresql+psycopg://postgres@/postgres?host=/tmp")
docs = Table(
    "docs",
    MetaData(),
    Column("id", Integer, primary_key=True),
    Column("tenant_id", Integer),
)
docs.metadata.create_all(engine)
with engine.begin() as conn:
    conn.execute(
        docs.insert(), [{"id": 11, "tenant_id": 1}, {"id": 22, "tenant_id": 2}]
    )


@app.get("/docs-list")
def documents(x_tenant: int = Header()):
    query = select(docs.c.id).where(docs.c.tenant_id == x_tenant).order_by(docs.c.id)
    with engine.connect() as conn:
        return list(conn.scalars(query))
