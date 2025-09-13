
import os, uuid
from datetime import date, timedelta
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Enum, ForeignKey, Integer, Text, Date, select, and_
from enum import Enum as PyEnum
from io import BytesIO
from fastapi.responses import StreamingResponse
from .auth import require_user

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

class HorseCategory(str, PyEnum):
    broodmare="broodmare"; racehorse="racehorse"; two_year_old="two_year_old"; yearling="yearling"; foal="foal"

class Base(DeclarativeBase): pass

class Horse(Base):
    __tablename__="horses"
    id:Mapped[str]=mapped_column(String, primary_key=True)
    user_id:Mapped[str]=mapped_column(String)
    name:Mapped[str]=mapped_column(String)
    birthdate:Mapped[Optional[date]]=mapped_column(Date, nullable=True)
    category:Mapped[HorseCategory]=mapped_column(Enum(HorseCategory))

class VaccineType(Base):
    __tablename__="vaccine_types"
    id:Mapped[int]=mapped_column(Integer, primary_key=True, autoincrement=True)
    code:Mapped[str]=mapped_column(String, unique=True)
    label_en:Mapped[str]=mapped_column(String)
    label_ja:Mapped[str]=mapped_column(String)

class ProgramTemplateDefault(Base):
    __tablename__="program_templates_default"
    id:Mapped[int]=mapped_column(Integer, primary_key=True, autoincrement=True)
    category:Mapped[HorseCategory]=mapped_column(Enum(HorseCategory))
    vaccine_code:Mapped[str]=mapped_column(String, ForeignKey("vaccine_types.code"))
    interval_months:Mapped[int]=mapped_column(Integer)
    booster_days:Mapped[int]=mapped_column(Integer, default=0)
    notes:Mapped[Optional[str]]=mapped_column(Text, nullable=True)

class ProgramTemplate(Base):
    __tablename__="program_templates"
    id:Mapped[int]=mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:Mapped[str]=mapped_column(String)
    category:Mapped[HorseCategory]=mapped_column(Enum(HorseCategory))
    vaccine_code:Mapped[str]=mapped_column(String, ForeignKey("vaccine_types.code"))
    interval_months:Mapped[int]=mapped_column(Integer)
    booster_days:Mapped[int]=mapped_column(Integer, default=0)
    notes:Mapped[Optional[str]]=mapped_column(Text, nullable=True)

class VaccineRecord(Base):
    __tablename__="vaccine_records"
    id:Mapped[str]=mapped_column(String, primary_key=True)
    user_id:Mapped[str]=mapped_column(String)
    horse_id:Mapped[str]=mapped_column(String, ForeignKey("horses.id"))
    vaccine_code:Mapped[str]=mapped_column(String, ForeignKey("vaccine_types.code"))
    manufacturer:Mapped[Optional[str]]=mapped_column(String)
    lot_no:Mapped[Optional[str]]=mapped_column(String)
    latest_date:Mapped[date]=mapped_column(Date)
    next_date:Mapped[date]=mapped_column(Date)

# Pydantic
class HorseIn(BaseModel):
    name:str; category:HorseCategory; birthdate:Optional[date]=None
class HorseOut(HorseIn): id:str
class RecordIn(BaseModel):
    horse_id:str; vaccine_code:str; manufacturer:Optional[str]=None; lot_no:Optional[str]=None; latest_date:date
class RecordOut(BaseModel):
    id:str; horse_id:str; vaccine_code:str; manufacturer:Optional[str]; lot_no:Optional[str]; latest_date:date; next_date:date

app = FastAPI(title="Advanced Backend")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS","http://localhost:3000").split(",")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

async def get_db():
    async with SessionLocal() as s: yield s

@app.get("/health") async def health(): return {"ok":True}

@app.get("/vaccines/types")
async def vtypes(db:AsyncSession=Depends(get_db)):
    rows=(await db.execute(select(VaccineType))).scalars().all()
    return [{"code":r.code,"label_en":r.label_en,"label_ja":r.label_ja} for r in rows]

@app.post("/horses", response_model=HorseOut)
async def create_horse(data:HorseIn, uid:str=Depends(require_user), db:AsyncSession=Depends(get_db)):
    hid=str(uuid.uuid4())
    await db.execute(Horse.__table__.insert().values(id=hid, user_id=uid, name=data.name, category=data.category, birthdate=data.birthdate))
    await db.commit()
    return HorseOut(id=hid, **data.model_dump())

@app.get("/horses", response_model=list[HorseOut])
async def list_horses(uid:str=Depends(require_user), db:AsyncSession=Depends(get_db)):
    rows=(await db.execute(select(Horse).where(Horse.user_id==uid))).scalars().all()
    return [HorseOut(id=r.id, name=r.name, category=r.category, birthdate=r.birthdate) for r in rows]

def add_months(d:date, m:int)->date:
    y=d.year+(d.month-1+m)//12; mo=(d.month-1+m)%12+1
    dim=[31,29 if (y%4==0 and (y%100!=0 or y%400==0)) else 28,31,30,31,30,31,31,30,31,30,31][mo-1]
    return date(y,mo,min(d.day,dim))

@app.post("/records", response_model=RecordOut)
async def create_record(data:RecordIn, uid:str=Depends(require_user), db:AsyncSession=Depends(get_db)):
    h=(await db.execute(select(Horse).where(and_(Horse.id==data.horse_id, Horse.user_id==uid)))).scalar_one_or_none()
    if not h: raise HTTPException(404,"horse not found")
    # pick template: user override then default
    t=(await db.execute(select(ProgramTemplate).where(and_(ProgramTemplate.user_id==uid, ProgramTemplate.category==h.category, ProgramTemplate.vaccine_code==data.vaccine_code)))).scalar_one_or_none()
    if not t:
        t=(await db.execute(select(ProgramTemplateDefault).where(and_(ProgramTemplateDefault.category==h.category, ProgramTemplateDefault.vaccine_code==data.vaccine_code)))).scalar_one_or_none()
    nextd = add_months(data.latest_date, t.interval_months if t else 12)
    rid=str(uuid.uuid4())
    await db.execute(VaccineRecord.__table__.insert().values(id=rid,user_id=uid,horse_id=data.horse_id,vaccine_code=data.vaccine_code,manufacturer=data.manufacturer,lot_no=data.lot_no,latest_date=data.latest_date,next_date=nextd))
    await db.commit()
    return RecordOut(id=rid, horse_id=data.horse_id, vaccine_code=data.vaccine_code, manufacturer=data.manufacturer, lot_no=data.lot_no, latest_date=data.latest_date, next_date=nextd)

@app.get("/records", response_model=list[RecordOut])
async def list_records(uid:str=Depends(require_user), db:AsyncSession=Depends(get_db)):
    rows=(await db.execute(select(VaccineRecord).where(VaccineRecord.user_id==uid))).scalars().all()
    return [RecordOut(id=r.id, horse_id=r.horse_id, vaccine_code=r.vaccine_code, manufacturer=r.manufacturer, lot_no=r.lot_no, latest_date=r.latest_date, next_date=r.next_date) for r in rows]

# certificate PDF (simple)
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
@app.get("/records/{record_id}/certificate.pdf")
async def cert(record_id:str, uid:str=Depends(require_user), db:AsyncSession=Depends(get_db)):
    r=(await db.execute(select(VaccineRecord).where(and_(VaccineRecord.id==record_id, VaccineRecord.user_id==uid)))).scalar_one_or_none()
    if not r: raise HTTPException(404,"not found")
    h=(await db.execute(select(Horse).where(Horse.id==r.horse_id))).scalar_one_or_none()
    v=(await db.execute(select(VaccineType).where(VaccineType.code==r.vaccine_code))).scalar_one_or_none()
    buf=BytesIO(); c=canvas.Canvas(buf, pagesize=A4); y=A4[1]-72
    c.setFont("Helvetica-Bold",20); c.drawString(72,y,"Vaccine Certificate"); y-=40
    c.setFont("Helvetica",12)
    for k,val in [("Horse",h.name if h else ""),("Category",h.category if h else ""),("Vaccine",v.label_en if v else r.vaccine_code),("Manufacturer",r.manufacturer or ""),("Lot",r.lot_no or ""),("Latest",r.latest_date.isoformat()),("Next",r.next_date.isoformat())]:
        c.drawString(72,y,f"{k}: {val}"); y-=18
    y-=20; c.drawString(72,y,"Signature: ____________________")
    c.showPage(); c.save(); buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf", headers={"Content-Disposition":f'inline; filename="certificate-{record_id}.pdf"'})
