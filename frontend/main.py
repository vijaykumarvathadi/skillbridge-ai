from fastapi import FastAPI, Form, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import fitz  # PyMuPDF
import re
import sqlite3
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect('skills.db')
    cursor = conn.cursor()
    # Table for Analysis
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,
            score INTEGER,
            timestamp DATETIME
        )
    ''')
    # Table for Real User Logins
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password TEXT
        )
    ''')
    # Add a default user if not exists
    cursor.execute("INSERT OR IGNORE INTO users (email, password) VALUES (?, ?)", 
                   ("student@college.edu", "password123"))
    conn.commit()
    conn.close()

init_db()

INDUSTRY_DATA = {
    "Full Stack Developer": ["html", "css", "javascript", "python", "git", "react.js", "node.js", "docker", "aws", "sql", "mongodb", "typescript"],
    "Data Scientist": ["python", "sql", "machine learning", "pandas", "numpy", "tableau", "aws", "statistics", "pytorch"]
}

@app.post("/api/login")
async def login(email: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect('skills.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return {"status": "success", "message": "Login successful"}
    else:
        raise HTTPException(status_code=401, detail="Invalid email or password")

@app.post("/api/analyze-resume")
async def analyze(target_role: str = Form(...), resume_text: str = Form(None), resume_file: UploadFile = File(None)):
    final_text = ""
    if resume_file:
        content = await resume_file.read()
        doc = fitz.open(stream=content, filetype="pdf")
        for page in doc:
            final_text += page.get_text()
    else:
        final_text = resume_text or ""

    text = final_text.lower()
    target_skills = INDUSTRY_DATA.get(target_role, INDUSTRY_DATA["Full Stack Developer"])
    
    matched = [skill for skill in target_skills if re.search(r'\b' + re.escape(skill) + r'\b', text)]
    missing = [skill for skill in target_skills if skill not in matched]
    score = int((len(matched) / len(target_skills)) * 100) if target_skills else 0
    
    conn = sqlite3.connect('skills.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO analysis_history (role, score, timestamp) VALUES (?, ?, ?)", 
                   (target_role, score, datetime.now()))
    conn.commit()
    conn.close()

    learning_path = []
    for i, skill in enumerate(missing[:3], 1):
        learning_path.append({
            "step": i, "skill": skill, "title": f"Master {skill.upper()}",
            "description": f"Companies are actively seeking expertise in {skill}."
        })
        
    trends = {
        "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
        "data": [65, 72, 80, 85, 92, 98] if target_role == "Full Stack Developer" else [40, 55, 60, 75, 82, 90]
    }
        
    return {
        "score": score,
        "matched_skills": matched,
        "missing_skills": missing,
        "learning_path": learning_path,
        "trends": trends
    }