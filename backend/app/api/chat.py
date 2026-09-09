from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import ThermalDetection
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.ai_chat_service import complete
from app.services.feature_engine import calculate_features
from app.services.classification_service import classify
from app.services.risk_service import assess_risk

router=APIRouter(tags=["AI chatbot"])
def evidence(db:Session,d:ThermalDetection)->dict:
    return {"detection":{"id":d.id,"latitude":d.latitude,"longitude":d.longitude,"acquired":f"{d.acq_date} {d.acq_time}","frp":d.frp},"features":calculate_features(db,d).model_dump(),"classification":classify(db,d).model_dump(),"risk":assess_risk(db,d).model_dump()}
@router.post("/api/chat",response_model=ChatResponse)
async def chat(body:ChatRequest,db:Session=Depends(get_db))->ChatResponse:
    ctx=None
    if body.hotspot_id is not None:
        d=db.get(ThermalDetection,body.hotspot_id)
        if not d: raise HTTPException(404,"Thermal detection not found")
        ctx=evidence(db,d)
    answer,model=await complete([x.model_dump() for x in body.messages],ctx)
    return ChatResponse(answer=answer,model=model,hotspot_id=body.hotspot_id)
@router.get("/api/firms/hotspots/{detection_id}/ai-explanation",response_model=ChatResponse)
async def explain(detection_id:int,db:Session=Depends(get_db))->ChatResponse:
    d=db.get(ThermalDetection,detection_id)
    if not d: raise HTTPException(404,"Thermal detection not found")
    answer,model=await complete([{"role":"user","content":"Give a concise operational explanation and review action."}],evidence(db,d))
    return ChatResponse(answer=answer,model=model,hotspot_id=d.id)
