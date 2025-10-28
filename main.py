
from fastapi import FastAPI, HTTPException, Depends, Query
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from sqlalchemy.exc import IntegrityError
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.limit_offset import LimitOffsetPage

DATABASE_URL = "sqlite:///./workout.db"

Base = declarative_base()
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Atleta(Base):
    __tablename__ = "atletas"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, index=True)
    cpf = Column(String, unique=True, index=True)
    categoria = Column(String, index=True)
    centro_treinamento = Column(String, index=True)


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Workout API DIO", version="1.0.0")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Criar atleta
@app.post("/atletas", status_code=201)
def criar_atleta(nome: str, cpf: str, categoria: str, centro_treinamento: str, db: Session = Depends(get_db)):
    novo = Atleta(nome=nome, cpf=cpf, categoria=categoria, centro_treinamento=centro_treinamento)
    db.add(novo)
    try:
        db.commit()
        db.refresh(novo)
        return {"id": novo.id, "mensagem": f"Atleta {nome} cadastrado com sucesso!"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=303,
            detail=f"Já existe um atleta cadastrado com o cpf: {cpf}"
        )


# Listar todos (com query params e paginação)
@app.get("/atletas", response_model=LimitOffsetPage[dict])
def listar_atletas(
    nome: str | None = Query(None, description="Filtrar por nome"),
    cpf: str | None = Query(None, description="Filtrar por CPF"),
    db: Session = Depends(get_db)
):
    query = db.query(Atleta)

    if nome:
        query = query.filter(Atleta.nome.contains(nome))
    if cpf:
        query = query.filter(Atleta.cpf == cpf)

    atletas = query.all()

    retorno = [
        {
            "nome": atleta.nome,
            "centro_treinamento": atleta.centro_treinamento,
            "categoria": atleta.categoria
        }
        for atleta in atletas
    ]
    return paginate(retorno)


# Obter atleta por ID
@app.get("/atletas/{atleta_id}")
def obter_atleta(atleta_id: int, db: Session = Depends(get_db)):
    atleta = db.query(Atleta).filter(Atleta.id == atleta_id).first()
    if not atleta:
        raise HTTPException(status_code=404, detail="Atleta não encontrado")
    return {
        "nome": atleta.nome,
        "cpf": atleta.cpf,
        "categoria": atleta.categoria,
        "centro_treinamento": atleta.centro_treinamento
    }


# Atualizar atleta
@app.put("/atletas/{atleta_id}")
def atualizar_atleta(atleta_id: int, nome: str, categoria: str, centro_treinamento: str, db: Session = Depends(get_db)):
    atleta = db.query(Atleta).filter(Atleta.id == atleta_id).first()
    if not atleta:
        raise HTTPException(status_code=404, detail="Atleta não encontrado")
    atleta.nome = nome
    atleta.categoria = categoria
    atleta.centro_treinamento = centro_treinamento
    db.commit()
    return {"mensagem": f"Atleta {nome} atualizado com sucesso!"}


# Deletar atleta
@app.delete("/atletas/{atleta_id}")
def deletar_atleta(atleta_id: int, db: Session = Depends(get_db)):
    atleta = db.query(Atleta).filter(Atleta.id == atleta_id).first()
    if not atleta:
        raise HTTPException(status_code=404, detail="Atleta não encontrado")
    db.delete(atleta)
    db.commit()
    return {"mensagem": f"Atleta {atleta.nome} deletado com sucesso!"}


add_pagination(app)
