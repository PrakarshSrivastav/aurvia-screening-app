from pathlib import Path
from statistics import mean
from typing import Annotated

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"

FiniteFloat = Annotated[float, Field(allow_inf_nan=False)]


class ThresholdRequest(BaseModel):
    stream_values: list[FiniteFloat] = Field(min_length=1)
    max_variance: float = Field(ge=0, allow_inf_nan=False)

    @field_validator("stream_values", mode="before")
    @classmethod
    def reject_string_values(cls, value):
        if isinstance(value, list):
            for number in value:
                if isinstance(number, (str, bool)) or number is None:
                    raise ValueError("stream_values must contain only numbers")
        return value

    @field_validator("max_variance", mode="before")
    @classmethod
    def reject_string_variance(cls, value):
        if isinstance(value, (str, bool)):
            raise ValueError("max_variance must be numeric")
        return value


class ValueCheck(BaseModel):
    value: float
    deviation: float
    exceeds: bool


class ThresholdResponse(BaseModel):
    average: float
    status: str
    values: list[ValueCheck]


app = FastAPI(title="Aurvia Threshold Verification")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = [
        {
            "field": ".".join(str(part) for part in err.get("loc", []) if part != "body"),
            "message": err.get("msg", "Invalid value"),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=400,
        content={"detail": "Invalid request payload", "errors": errors},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


def calculate_mean(numbers: list[float]) -> float:
    # statistics.mean sums exactly, so very large values don't overflow to inf.
    return float(mean(numbers))


def check_threshold(numbers: list[float], average: float, max_variance: float) -> str:
    for number in numbers:
        if abs(number - average) > max_variance:
            return "CRITICAL"
    return "STABLE"


def check_each_value(numbers: list[float], average: float, max_variance: float) -> list[ValueCheck]:
    # How far each value is from the average, and whether it's over the limit.
    results = []
    for number in numbers:
        deviation = abs(number - average)
        results.append(ValueCheck(value=number, deviation=deviation, exceeds=deviation > max_variance))
    return results


@app.post("/api/threshold", response_model=ThresholdResponse)
async def verify_threshold(request: ThresholdRequest) -> ThresholdResponse:
    average = calculate_mean(request.stream_values)
    status = check_threshold(request.stream_values, average, request.max_variance)
    values = check_each_value(request.stream_values, average, request.max_variance)
    return ThresholdResponse(average=average, status=status, values=values)


# Mounted last so it doesn't shadow the /api routes above.
app.mount("/", StaticFiles(directory=TEMPLATES_DIR, html=True), name="ui")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
