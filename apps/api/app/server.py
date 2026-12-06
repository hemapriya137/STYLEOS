from .creative import router as creative_router
from .travel import router as travel_router
from .main import app

app.include_router(creative_router)
app.include_router(travel_router)
