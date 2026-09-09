"""Grounded Gemini/DeepSeek chatbot; deterministic operational scores stay authoritative."""
import json
import httpx
from fastapi import HTTPException
from app.core.config import get_settings
SYSTEM = "You are AgniDrishti AI. Explain only supplied FIRMS evidence. Never invent detections, weather, facilities, imagery, scores, or actions. Deterministic risk and classification values are authoritative; do not recalculate them. Clearly state unavailable context."

async def complete(messages: list[dict[str,str]], evidence: dict | None = None) -> tuple[str,str]:
    s=get_settings(); prompt=SYSTEM+("\nEvidence:\n"+json.dumps(evidence,default=str) if evidence else "")
    if s.ai_provider.lower()=="gemini":
        if not s.gemini_api_key: raise HTTPException(503,"Gemini is not configured. Set GEMINI_API_KEY in .env.")
        payload={"systemInstruction":{"parts":[{"text":prompt}]},"contents":[{"role":"model" if x["role"]=="assistant" else "user","parts":[{"text":x["content"]}]} for x in messages],"generationConfig":{"temperature":0.2,"maxOutputTokens":700}}
        url=f"https://generativelanguage.googleapis.com/v1beta/models/{s.gemini_model}:generateContent"; headers={"x-goog-api-key":s.gemini_api_key}
        try:
            async with httpx.AsyncClient(timeout=60) as c: r=await c.post(url,headers=headers,json=payload)
            r.raise_for_status(); data=r.json(); answer="".join(p.get("text","") for p in data["candidates"][0]["content"]["parts"])
            if not answer: raise ValueError("empty completion")
            return answer,s.gemini_model
        except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError) as e: raise HTTPException(502,"Gemini completion failed") from e
    if not s.deepseek_api_key: raise HTTPException(503,"DeepSeek is not configured. Set DEEPSEEK_API_KEY in .env.")
    payload={"model":s.deepseek_model,"messages":[{"role":"system","content":prompt},*messages],"temperature":0.2,"max_tokens":700,"stream":False}
    try:
        async with httpx.AsyncClient(timeout=60) as c: r=await c.post(s.deepseek_base_url.rstrip("/")+"/chat/completions",headers={"Authorization":f"Bearer {s.deepseek_api_key}"},json=payload)
        r.raise_for_status(); data=r.json(); return str(data["choices"][0]["message"]["content"]),s.deepseek_model
    except (httpx.HTTPError,KeyError,IndexError,TypeError) as e: raise HTTPException(502,"DeepSeek completion failed") from e
