"""Schémas Pydantic (contrats d'API)."""

from app.schemas.auth import LoginRequest, LoginResponse, TokenPayload
from app.schemas.common import Message, Page, PageMeta
from app.schemas.customer import (
    CustomerRead,
    CustomerTextCreate,
    CustomerTextRead,
    CustomerUpdate,
)
from app.schemas.dashboard import (
    AdminDashboard,
    AnalystDashboard,
    ClientDashboard,
    DistributionItem,
    PredictionOverTimeItem,
    RecentPrediction,
)
from app.schemas.dataset import (
    DatasetRead,
    DatasetValidationReport,
    ImportResult,
    PreprocessReport,
)
from app.schemas.evaluation import (
    ComparisonRow,
    CostComparisonResponse,
    EvaluationResponse,
)
from app.schemas.explanation import ExplanationRead, ExplanationSet
from app.schemas.model import (
    JobAccepted,
    JobStatusResponse,
    ModelRead,
    TrainFusionRequest,
    TrainRequest,
)
from app.schemas.prediction import (
    PredictBinaryRequest,
    PredictRequest,
    PredictionDetail,
    PredictionRead,
    RiskCustomerRead,
)
from app.schemas.user import UserCreate, UserRead, UserUpdate

__all__ = [
    "LoginRequest",
    "LoginResponse",
    "TokenPayload",
    "Message",
    "Page",
    "PageMeta",
    "UserCreate",
    "UserRead",
    "UserUpdate",
    "CustomerRead",
    "CustomerUpdate",
    "CustomerTextCreate",
    "CustomerTextRead",
    "DatasetRead",
    "ImportResult",
    "DatasetValidationReport",
    "PreprocessReport",
    "ModelRead",
    "TrainRequest",
    "TrainFusionRequest",
    "JobAccepted",
    "JobStatusResponse",
    "PredictRequest",
    "PredictBinaryRequest",
    "PredictionRead",
    "PredictionDetail",
    "RiskCustomerRead",
    "ExplanationRead",
    "ExplanationSet",
    "ComparisonRow",
    "EvaluationResponse",
    "CostComparisonResponse",
    "AnalystDashboard",
    "AdminDashboard",
    "ClientDashboard",
    "DistributionItem",
    "PredictionOverTimeItem",
    "RecentPrediction",
]
