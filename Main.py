from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from ortools.sat.python import cp_model

app = FastAPI(title="FestRescue AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

events = [
    {"id": "E01", "name": "AI Workshop", "attendees": 200, "staff": 4, "cost": 15000},
    {"id": "E02", "name": "Coding Competition", "attendees": 100, "staff": 3, "cost": 10000},
    {"id": "E03", "name": "Robotics Workshop", "attendees": 150, "staff": 3, "cost": 12000},
    {"id": "E04", "name": "Tech Quiz", "attendees": 80, "staff": 2, "cost": 8000}
]

venues = [
    {"id": "V01", "name": "Room A", "capacity": 120},
    {"id": "V02", "name": "Room B", "capacity": 220},
    {"id": "V03", "name": "Room C", "capacity": 180}
]

class CrisisRequest(BaseModel):
    budget: int = 350000
    closed_venues: list[str] = ["V01", "V03"]
    cancelled_events: list[str] = ["E01"]

@app.get("/")
def home():
    return {"message": "FestRescue AI Backend is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/api/simulate")
def simulate(request: CrisisRequest):
    available_events = [
        e for e in events if e["id"] not in request.cancelled_events
    ]

    available_venues = [
        v for v in venues if v["id"] not in request.closed_venues
    ]

    model = cp_model.CpModel()
    slots = ["10 AM", "12 PM", "2 PM"]
    x = {}

    for e in available_events:
        for v in available_venues:
            for s in slots:
                x[e["id"], v["id"], s] = model.NewBoolVar(
                    f'{e["id"]}_{v["id"]}_{s}'
                )

    for e in available_events:
        model.Add(sum(
            x[e["id"], v["id"], s]
            for v in available_venues for s in slots
        ) <= 1)

    for v in available_venues:
        for s in slots:
            model.Add(sum(
                x[e["id"], v["id"], s]
                for e in available_events
            ) <= 1)

    for e in available_events:
        for v in available_venues:
            if v["capacity"] < e["attendees"]:
                for s in slots:
                    model.Add(x[e["id"], v["id"], s] == 0)

    for s in slots:
        model.Add(sum(
            e["staff"] * x[e["id"], v["id"], s]
            for e in available_events for v in available_venues
        ) <= 50)

    model.Add(sum(
        e["cost"] * x[e["id"], v["id"], s]
        for e in available_events
        for v in available_venues
        for s in slots
    ) <= request.budget)

    model.Maximize(sum(x.values()))

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    schedule = []

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        for e in available_events:
            for v in available_venues:
                for s in slots:
                    if solver.Value(x[e["id"], v["id"], s]):
                        schedule.append({
                            "event_id": e["id"],
                            "event_name": e["name"],
                            "venue": v["name"],
                            "venue_id": v["id"],
                            "time": s,
                            "attendees": e["attendees"],
                            "staff": e["staff"],
                            "cost": e["cost"]
                        })

    spending = sum(item["cost"] for item in schedule)
    assigned = sum(item["staff"] for item in schedule)

    return {
        "project": "FestRescue AI",
        "status": "success",
        "budget": request.budget,
        "total_spending": spending,
        "remaining_budget": request.budget - spending,
        "scheduled_events": len(schedule),
        "unassigned_volunteers": 50 - assigned,
        "schedule": schedule,
        "change_log": [
            "Speaker cancellation: E01 removed.",
            "Venue closure: unavailable venues removed.",
            "Budget updated."
        ]
    }
