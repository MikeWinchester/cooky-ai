from pydantic import BaseModel

class HealthCheck(BaseModel):
    status: str = "OK"
    model_status: str
    db_status: str = "N/A"
    version: str = "1.0.0"