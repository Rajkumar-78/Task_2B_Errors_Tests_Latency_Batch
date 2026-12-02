from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends, Header, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from typing import Optional
from sentence_transformers import SentenceTransformer
import numpy as np, os, fitz, io
from docx import Document

API_KEY=os.getenv("API_KEY","week6-demo-key")
def require_key(x_api_key: str | None = Header(default=None)):
    if x_api_key != API_KEY: raise HTTPException(401,"Invalid or missing API key")
class SearchRequest(BaseModel):
    query:str=Field(min_length=1)
    top_k:int=Field(default=5,ge=1,le=20)
    doc_type:Optional[str]=None
    source:Optional[str]=None
    min_score:float=Field(default=0.0,ge=0.0,le=1.0)

@asynccontextmanager
async def lifespan(app:FastAPI):
    app.state.model=SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    app.state.documents={}
    yield
app=FastAPI(title="Task 2B - Complete Semantic Search",lifespan=lifespan)

def extract(filename,content):
    ext=Path(filename).suffix.lower()
    if ext not in (".pdf",".docx",".txt"): raise HTTPException(415,"Only PDF, DOCX and TXT files are supported")
    if not content: raise HTTPException(400,"Uploaded file is empty")
    if ext==".pdf":
        pdf=fitz.open(stream=content,filetype="pdf")
        pages=[(i+1,p.get_text().strip()) for i,p in enumerate(pdf)]
    elif ext==".docx":
        doc=Document(io.BytesIO(content)); pages=[(1,"\n".join(p.text for p in doc.paragraphs).strip())]
    else: pages=[(1,content.decode("utf-8-sig").strip())]
    chunks=[{"source":filename,"page":n,"section":"Document","text":t,"doc_type":Path(filename).suffix[1:]} for n,t in pages if t]
    if not chunks: raise HTTPException(400,"File contains no readable text")
    return chunks

@app.get("/health")
def health(): return {"status":"ok"}
@app.get("/documents",dependencies=[Depends(require_key)])
def documents():
    return {"documents":[{"source":k,"chunks":len(v)} for k,v in app.state.documents.items()]}

def run_search(data):
    q=app.state.model.encode([data.query],normalize_embeddings=True)[0]
    results=[]
    for chunk in sum(app.state.documents.values(),[]):
        if data.source and chunk["source"]!=data.source: continue
        if data.doc_type and chunk["doc_type"]!=data.doc_type: continue
        score=float(np.dot(q,chunk["vector"]))
        if score>=data.min_score:
            results.append({k:v for k,v in chunk.items() if k not in ("vector","doc_type")}|{"score":round(score,4)})
    results.sort(key=lambda x:x["score"],reverse=True)
    return results[:data.top_k]

@app.post("/search",dependencies=[Depends(require_key)])
def search(data:SearchRequest):
    if not data.query.strip(): raise HTTPException(422,"query must not be blank")
    return {"results":run_search(data)}

@app.post("/documents",dependencies=[Depends(require_key)])
async def upload(file:UploadFile=File(...)):
    name=Path(file.filename or "").name
    chunks=extract(name,await file.read())
    try:
        vectors=app.state.model.encode([c["text"] for c in chunks],normalize_embeddings=True)
        app.state.documents[name]=[{**c,"vector":v} for c,v in zip(chunks,vectors)]
    except Exception: raise HTTPException(503,"Storage or embedding service unavailable")
    return {"source":name,"chunks":len(chunks),"status":"indexed"}

@app.delete("/documents/{source}",dependencies=[Depends(require_key)])
def delete(source:str):
    if source not in app.state.documents: raise HTTPException(404,"Document not found")
    count=len(app.state.documents.pop(source))
    return {"source":source,"deleted_chunks":count,"status":"deleted"}

@app.post("/search/batch",dependencies=[Depends(require_key)])
def batch_search(items:list[SearchRequest]):
    if not items: raise HTTPException(422,"At least one query is required")
    return {"results":[{"query":x.query,"results":run_search(x)} for x in items]}
