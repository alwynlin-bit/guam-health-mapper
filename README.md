# Guam Health Mapper 🗺️

An open-source interactive map of licensed health providers in Guam — searchable by name, board, village, and license status.

**Live data from [Guam HPLO](https://guamhplo.org/hplo/providers) — 421+ providers across 9 licensing boards.**

## What it does

- 🗺️ Interactive Leaflet map with clustered markers
- 🔍 Search by provider name or license number
- 🏥 Filter by board (physicians, nurses, dentists, pharmacists, etc.)
- 🏘️ Filter by village
- ✅ Filter by license status (Valid / Expired)
- 📋 Click any marker for full provider details

## Stack

| Layer | Technology |
|---|---|
| Data collection | Python + BeautifulSoup (from HPLO web directory) |
| Database | SQLite (PostgreSQL-compatible schema) |
| Backend API | FastAPI (Python) |
| Map frontend | Leaflet.js + Vanilla JS |
| Hosting | Any Linux VPS or Oracle Cloud Free Tier |

## Quick Start

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/guam-health-mapper.git
cd guam-health-mapper

# 2. Install dependencies
pip install fastapi uvicorn requests beautifulsoup4

# 3. Collect data from HPLO
python collect_providers.py

# 4. Seed database
cd backend && python seed.py

# 5. Run server
uvicorn main:app --reload --port 8000

# Open http://localhost:8000
```

## API Endpoints

| Endpoint | Description |
|---|---|
| `GET /api/providers` | Paginated provider list with filters |
| `GET /api/providers/geo` | GeoJSON for map rendering |
| `GET /api/stats` | Aggregate KPIs |
| `GET /api/boards` | All licensing boards |
| `GET /api/villages` | All villages |
| `GET /api/providers/{id}` | Single provider detail |

## Data Sources

- **Guam HPLO Provider Directory**: https://web.guamhplo.org/directory/
- **Guam DPHSS**: https://dphss.guam.gov
- **Guam BSP GIS**: https://bsp.guam.gov/gis/

## Deployment (Free)

**Oracle Cloud Free Tier** (recommended):
1. Create a free VM instance (Ampere A1, always free)
2. Install Python 3.11+, clone repo, follow Quick Start
3. Use `systemd` or `screen` to keep server running
4. Point a domain to your VM's IP

## License

MIT — free to use, modify, and distribute. See [LICENSE](LICENSE).

## Contributing

Pull requests welcome. Priority needs:
- Address/phone data for providers
- Full data collection (all pages, not just first 5 per board)
- Village boundary GeoJSON overlay
- Chamorro language support
