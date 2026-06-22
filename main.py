from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel
from typing import List, Optional

SQLALCHEMY_DATABASE_URL = "sqlite:///./frota.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class VeiculoDB(Base):
    __tablename__ = "veiculos"
    id = Column(Integer, primary_key=True, index=True)
    placa = Column(String, unique=True, index=True)
    marca = Column(String)
    modelo =Column(String)
    ano = Column(Integer)
    status = Column(String, default="Ativo") 

class ManutencaoDB(Base):
    __tablename__ = "manutencoes"
    id = Column(Integer, primary_key=True, index=True)
    veiculo_id = Column(Integer, ForeignKey("veiculos.id"))
    descricao = Column(String) 
    custo = Column(Float)

Base.metadata.create_all(bind=engine)

class VeiculoCreate(BaseModel):
    placa: str
    marca: str
    modelo: str
    ano: int
    status: Optional[str] = "Ativo"

class VeiculoResponse(VeiculoCreate):
    id: int
    class Config:
        from_attributes = True

class ManutencaoCreate(BaseModel):
    veiculo_id: int
    descricao: str
    custo: float

class ManutencaoResponse(ManutencaoCreate):
    id: int
    class Config:
        from_attributes = True

app = FastAPI(title="Regittos CAR API", description="API para Gestão de Frotas e Manutenção")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/veiculos/", response_model=VeiculoResponse, tags=["Veículos"])
def criar_veiculo(veiculo: VeiculoCreate, db: Session = Depends(get_db)):
    
    db_veiculo = db.query(VeiculoDB).filter(VeiculoDB.placa == veiculo.placa).first()
    if db_veiculo:
        raise HTTPException(status_code=400, detail="Placa já registrada na base de dados.")
      
    novo_veiculo = VeiculoDB(**veiculo.dict())
    db.add(novo_veiculo)
    db.commit()
    db.refresh(novo_veiculo)
    return novo_veiculo

@app.get("/veiculos/", response_model=List[VeiculoResponse], tags=["Veículos"])
def listar_veiculos(db: Session = Depends(get_db)):
    veiculos = db.query(VeiculoDB).all()
    return veiculos 


@app.post("/manutencoes/", response_model=ManutencaoResponse, tags=["Manutenções"])
def registrar_manutencao(manutencao: ManutencaoCreate, db: Session = Depends(get_db)):
    
    veiculo = db.query(VeiculoDB).filter(VeiculoDB.id == manutencao.veiculo_id).first()
    if not veiculo:
        raise HTTPException(status_code=404, detail="Veículo não encontrado na frota.") 
    
    nova_manutencao = ManutencaoDB(**manutencao.dict())
    db.add(nova_manutencao)
    db.commit()
    db.refresh(nova_manutencao)
    return nova_manutencao

@app.get("/veiculos/{veiculo_id}/manutencoes/", response_model=List[ManutencaoResponse], tags=["Manutenções"])
def listar_manutencoes_veiculo(veiculo_id: int, db: Session = Depends(get_db)):
    
    manutencoes = db.query(ManutencaoDB).filter(ManutencaoDB.veiculo_id == veiculo_id).all()
    return manutencoes

@app.put("/veiculos/{veiculo_id}", response_model=VeiculoResponse, tags=["Veículos"])
def atualizar_veiculo(veiculo_id: int, veiculo_atualizado: VeiculoCreate, db: Session = Depends(get_db)):
    
    db_veiculo = db.query(VeiculoDB).filter(VeiculoDB.id == veiculo_id).first()
    if not db_veiculo:
        raise HTTPException(status_code=404, detail="Veículo não encontrado.")
    
    placa_existente = db.query(VeiculoDB).filter(VeiculoDB.placa == veiculo_atualizado.placa, VeiculoDB.id != veiculo_id).first()
    if placa_existente:
        raise HTTPException(status_code=400, detail="Esta placa já está registrada em outro veículo.")
    
    db_veiculo.placa = veiculo_atualizado.placa
    db_veiculo.modelo = veiculo_atualizado.modelo
    db_veiculo.ano = veiculo_atualizado.ano
    db_veiculo.status = veiculo_atualizado.status
    
    db.commit()
    db.refresh(db_veiculo)
    return db_veiculo

@app.delete("/veiculos/{veiculo_id}", tags=["Veículos"])
def deletar_veiculo(veiculo_id: int, db: Session = Depends(get_db)):
    
    db_veiculo = db.query(VeiculoDB).filter(VeiculoDB.id == veiculo_id).first()
    if not db_veiculo:
        raise HTTPException(status_code=404, detail="Veículo não encontrado.")
    
    db.delete(db_veiculo)
    db.commit()
    return {"detail": f"Veículo com ID {veiculo_id} e placa {db_veiculo.placa} deletado com sucesso."}