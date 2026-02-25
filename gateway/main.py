from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.responses import JSONResponse
import httpx

# JWT imports
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

app = FastAPI(title="API Gateway", version="1.0.0")

# ===============================
# Microservice URLs
# ===============================
SERVICES = {
    "student": "http://localhost:8001",
    "course": "http://localhost:8002"
}

# ===============================
# JWT CONFIGURATION
# ===============================
SECRET_KEY = "mysecretkey"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Fake user for login
fake_user = {
    "username": "admin",
    "password": "admin123"
}

# ===============================
# JWT TOKEN FUNCTIONS
# ===============================
def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=403, detail="Invalid or expired token")

# ===============================
# LOGIN ENDPOINT
# ===============================
@app.post("/login")
def login(username: str, password: str):
    if username != fake_user["username"] or password != fake_user["password"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": username})
    return {"access_token": token, "token_type": "bearer"}

# ===============================
# REQUEST LOGGING MIDDLEWARE
# ===============================
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = datetime.utcnow()

    response = await call_next(request)

    process_time = (datetime.utcnow() - start_time).total_seconds()

    print(f"[LOG] {request.method} {request.url.path} "
          f"Status: {response.status_code} "
          f"Time: {process_time:.4f}s")

    return response

# ===============================
# FORWARD REQUEST FUNCTION
# ===============================
async def forward(service, path, method, json=None):
    if service not in SERVICES:
        raise HTTPException(status_code=404, detail="Service not found")

    url = f"{SERVICES[service]}{path}"

    async with httpx.AsyncClient() as client:
        try:
            if method == "GET":
                res = await client.get(url)
            elif method == "POST":
                res = await client.post(url, json=json)
            elif method == "PUT":
                res = await client.put(url, json=json)
            elif method == "DELETE":
                res = await client.delete(url)

            return JSONResponse(
                content=res.json() if res.text else None,
                status_code=res.status_code
            )

        except httpx.RequestError:
            raise HTTPException(
                status_code=503,
                detail={"message": "Service unavailable", "service": service}
            )

# ===============================
# ROOT
# ===============================
@app.get("/")
def root():
    return {"message": "Gateway running"}

# ===============================
# STUDENT ROUTES (PROTECTED)
# ===============================
@app.get("/gateway/students")
async def get_students(user=Depends(verify_token)):
    return await forward("student", "/api/students", "GET")

@app.post("/gateway/students")
async def add_student(request: Request, user=Depends(verify_token)):
    body = await request.json()
    return await forward("student", "/api/students", "POST", body)

# ===============================
# COURSE ROUTES (PROTECTED)
# ===============================
@app.get("/gateway/courses")
async def get_courses(user=Depends(verify_token)):
    return await forward("course", "/api/courses", "GET")

@app.get("/gateway/courses/{course_id}")
async def get_course(course_id: int, user=Depends(verify_token)):
    return await forward("course", f"/api/courses/{course_id}", "GET")

@app.post("/gateway/courses")
async def add_course(request: Request, user=Depends(verify_token)):
    body = await request.json()
    return await forward("course", "/api/courses", "POST", body)

@app.put("/gateway/courses/{course_id}")
async def update_course(course_id: int, request: Request, user=Depends(verify_token)):
    body = await request.json()
    return await forward("course", f"/api/courses/{course_id}", "PUT", body)

@app.delete("/gateway/courses/{course_id}")
async def delete_course(course_id: int, user=Depends(verify_token)):
    return await forward("course", f"/api/courses/{course_id}", "DELETE")