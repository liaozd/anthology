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
        problem_zh=(
            "美国卡车单程受 500 英里续航与 10 MPG 油耗限制,而沿途各加油站的油价差异很大。"
            "手工规划最便宜的加油组合既慢又容易漏,而可交互地图通常还要再买一份瓦片或路径规划订阅。"
        ),
        solution_zh=(
            "Django REST 接口在本地解析起终点,最多调用一次外部路径规划(重复行程因 SQLite "
            "路线缓存而零调用),在路线走廊内匹配已导入的油价目录中的加油站,并用精确动态规划求出加油方案。"
            "同一份响应驱动 Leaflet/OpenStreetMap 页面,查看时无需任何 API key。"
        ),
        stack_zh=(
            "Django REST Framework\n"
            "SQLite(WAL)\n"
            "Python 动态规划\n"
            "Leaflet + OpenStreetMap\n"
            "Docker + Gunicorn"
        ),
        results_zh=(
            "未缓存路线只调用一次外部路径规划,命中缓存则为 0 次\n"
            "在续航与油耗约束下得到全局最优的多站加油方案\n"
            "结构化 JSON,含 GeoJSON 与 encoded polyline\n"
            "每个方案都配一张无需 key 的可交互地图"
        ),
    ),
    title_zh="TankHop — 加油成本最优路线规划",
    summary_zh=(
        "给定美国本土的起点与终点,TankHop 规划出加油最省的多站路线——未缓存行程每次只调用"
        "一次路径规划接口——并同时返回 JSON 与一张无需 key 的可交互地图。"
    ),
    tags_zh=("django", "DRF", "算法", "Leaflet", "SQLite"),
)
