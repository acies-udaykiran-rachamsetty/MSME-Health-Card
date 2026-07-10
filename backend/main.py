from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
import uvicorn

# Import routers
from routers.profiles import router as profiles_router
from routers.scoring import router as scoring_router

app = FastAPI(title="MSME Financial Health Card API", version="1.0.0")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(profiles_router)
app.include_router(scoring_router)

@app.get("/")
def read_root():
    return {"message": "MSME Financial Health Card API is running. Go to /docs for API documentation."}

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "version": "1.0.0"}

# Mangum adapter for AWS Lambda
handler = Mangum(app)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
