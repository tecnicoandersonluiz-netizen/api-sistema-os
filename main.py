import os
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg2
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel

app = FastAPI(title="API Gestão de OS")

# Permite acesso CORS para o frontend publicado
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.getenv("DATABASE_URL")


def get_db():
    if not DATABASE_URL:
        raise RuntimeError("Variável de ambiente DATABASE_URL não definida.")
    # O Neon exige SSL; a connection string do Neon já costuma incluir sslmode=require
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


class OSBase(BaseModel):
    codigo: Optional[str] = None
    cliente: str
    local: str
    tecnico: str
    status: str
    problema: str
    servico: Optional[str] = ""
    dataAbertura: Optional[str] = None
    dataConclusao: Optional[str] = None


class OSStatusUpdate(BaseModel):
    status: str
    dataConclusao: Optional[str] = None


@app.get("/")
def healthcheck():
    return {"status": "ok", "servico": "API Gestão de OS"}


@app.get("/api/ordens")
def listar_ordens():
    conn = None
    try:
        conn = get_db()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM ordens_servico ORDER BY id DESC;")
            rows = cursor.fetchall()

        return [
            {
                "id": r["id"],
                "codigo": str(r["codigo"]) if r["codigo"] is not None else "",
                "cliente": str(r["cliente"]) if r["cliente"] is not None else "",
                "local": str(r["local"]) if r["local"] is not None else "",
                "tecnico": str(r["tecnico"]) if r["tecnico"] is not None else "",
                "status": str(r["status"]) if r["status"] is not None else "",
                "problema": str(r["problema"]) if r["problema"] is not None else "",
                "servico": str(r["servico"]) if r["servico"] is not None else "",
                "dataAbertura": str(r["data_abertura"]) if r["data_abertura"] is not None else "",
                "dataConclusao": str(r["data_conclusao"]) if r["data_conclusao"] is not None else "",
            }
            for r in rows
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.post("/api/ordens")
def criar_ordem(os_item: OSBase):
    conn = None
    try:
        conn = get_db()
        with conn.cursor() as cursor:
            query = """
                INSERT INTO ordens_servico (codigo, cliente, local, tecnico, status, problema, servico, data_abertura, data_conclusao)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;
            """
            cursor.execute(
                query,
                (
                    os_item.codigo,
                    os_item.cliente,
                    os_item.local,
                    os_item.tecnico,
                    os_item.status,
                    os_item.problema,
                    os_item.servico,
                    os_item.dataAbertura,
                    os_item.dataConclusao,
                ),
            )
            new_id = cursor.fetchone()["id"]
        conn.commit()
        return {"status": "success", "id": new_id}
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.put("/api/ordens/{os_id}")
def editar_ordem(os_id: int, os_item: OSBase):
    conn = None
    try:
        conn = get_db()
        with conn.cursor() as cursor:
            query = """
                UPDATE ordens_servico
                SET cliente = %s, local = %s, tecnico = %s, status = %s, problema = %s, servico = %s, data_conclusao = %s, atualizado_em = NOW()
                WHERE id = %s;
            """
            cursor.execute(
                query,
                (
                    os_item.cliente,
                    os_item.local,
                    os_item.tecnico,
                    os_item.status,
                    os_item.problema,
                    os_item.servico,
                    os_item.dataConclusao,
                    os_id,
                ),
            )
        conn.commit()
        return {"status": "success", "id": os_id}
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.patch("/api/ordens/{os_id}/status")
def atualizar_status(os_id: int, payload: OSStatusUpdate):
    conn = None
    try:
        conn = get_db()
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE ordens_servico SET status = %s, data_conclusao = %s, atualizado_em = NOW() WHERE id = %s;",
                (payload.status, payload.dataConclusao, os_id),
            )
        conn.commit()
        return {"status": "success", "id": os_id}
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)