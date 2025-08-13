from pydantic import BaseModel, ConfigDict

class HealthCheck(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    status: str = "OK"
    model_status: str
    db_status: str = "N/A"
    version: str = "1.0.0"