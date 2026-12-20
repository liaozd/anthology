"""TankHop: mounted on this platform under a site path, behind the platform
login (see docs/deployment.md, "Path-mounted external applications"). It is
framed by the embed host page; the application's own service and database
stay independent."""
from common.registry import CaseStudy, ExternalProjectMeta

META = ExternalProjectMeta(
    slug="tankhop",
    title="TankHop — Cost-Optimal Fuel Stop Planning",
    url="/ext/tankhop/",
    embed=True,
    initial_visibility="restricted",
    summary=(
        "Given a start and finish in the contiguous United States, TankHop "
        "plans the cheapest multi-stop refuelling route — one routing API call "
        "per uncached trip — and returns JSON plus a key-free interactive map."
    ),
    tags=("django", "drf", "algorithms", "leaflet", "sqlite"),
    case_study=CaseStudy(
        problem=(
            "A US truck leg is capped by a 500-mile range and 10 MPG, while "
            "fuel prices vary widely between stations along the corridor. "
            "Planning the cheapest set of stops by hand is slow, and an "
            "interactive map usually needs yet another billed tile or routing "
            "subscription."
        ),
        solution=(
            "A Django REST API resolves the endpoints locally, fetches the "
            "driving route with at most one external routing call (none on "
            "repeat trips, thanks to a SQLite route cache), matches stations "
            "from an imported fuel-price catalogue inside the route corridor, "
            "and solves the fueling plan with an exact dynamic program. The "
            "same response feeds a Leaflet/OpenStreetMap page that needs no "
            "API key to view."
        ),
        stack=(
            "Django REST Framework\n"
            "SQLite (WAL)\n"
            "Python dynamic programming\n"
            "Leaflet + OpenStreetMap\n"
            "Docker + Gunicorn"
        ),
        results=(
            "One external routing call per uncached route, zero on cache hits\n"
            "Globally optimal multi-stop plan under the range and efficiency "
            "constraints\n"
            "Structured JSON with GeoJSON and encoded polyline\n"
            "Key-free interactive map for every plan"
        ),
    ),
)
