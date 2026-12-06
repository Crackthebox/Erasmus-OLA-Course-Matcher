from fastapi import FastAPI

app = FastAPI(title="CourseMatch API")


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "CourseMatch API is running"}