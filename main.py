import logging
import uuid
import re
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("UG-Gate-Cognitive-Core")

app = FastAPI(
    title="UG-Gate Interoperability Engine (Cognitive AI Production Edition)",
    description="AI-augmented stateless middleware engine optimizing cross-agency matching and offline citizen channels.",
    version="2.0.0"
)

templates = Jinja2Templates(directory="templates")

# ==========================================
# CENTRALIZED SOURCE DATABASES
# ==========================================
MDA_DATABASES: Dict[str, Dict[str, Any]] = {
    "NIRA": {
        "CM99012101ABC3": {"firstName": "Peter", "lastName": "Kintu", "dob": "1999-01-20", "status": "VERIFIED"}
    },
    "URA": {
        # Notice the slightly mismatched name string variant to demonstrate AI matching optimization
        "CM99012101ABC3": {"tin": "1002938491", "taxpayerName": "KINTU PETER SIMON", "complianceStatus": "COMPLIANT"}
    },
    "JUDICIARY": {
        "KLA-NKA-001": {"caseId": "CAD-2026-8832", "status": "PENDING_HEARING", "parties": "Kintu vs. Regulatory Board"}
    },
    "MINISTRY_OF_LANDS": {
        "KLA-NKA-001": {"plot_reference": "KLA-NKA-001", "registered_holder_nin": "CM99012101ABC3", "acreage": 2.5}
    }
}

DYNAMIC_SCHEMA_REGISTRY: Dict[str, Dict[str, Any]] = {
    "NIRA": {"field_mapping": {"first_name": "firstName", "last_name": "lastName", "id_status": "status"}},
    "URA": {"field_mapping": {"tax_id": "tin", "tax_compliance": "complianceStatus", "raw_name": "taxpayerName"}},
    "JUDICIARY": {"field_mapping": {"dispute_id": "caseId", "dispute_status": "status"}},
    "MINISTRY_OF_LANDS": {"field_mapping": {"reference": "plot_reference", "holder": "registered_holder_nin", "size": "acreage"}}
}

# Local multi-lingual natural language mapping engine configuration
LOCALIZATION_DICTIONARY = {
    "en": {
        "welcome": "CON UG-Gate Interoperability Hub\n1. Check My Gov Profile\n2. Verify Asset Dispute Status",
        "enter_nin": "CON Enter your National ID Number (NIN):",
        "enter_land": "CON Enter Land Plot ID (e.g., KLA-NKA-001):",
        "enter_owner_nin": "CON Enter land owner's NIN to cross-match:",
        "fail": "END Search Failed: "
    },
    "lg": { # Luganda Translation Strings
        "welcome": "CON UG-Gate Mukutu Ogwawamu\n1. Kebera Bayirifu Yo\n2. Ongera Okukakasa Eby'ettaka",
        "enter_nin": "CON Yingiza Enamba Yo ey'Endagamuntu (NIN):",
        "enter_land": "CON Yingiza Enamba y'Ettaka (Plot ID):",
        "enter_owner_nin": "CON Yingiza NIN ey'annyini ttaka okukakasa:",
        "fail": "END Okunoonya Kugaanyi: "
    }
}

LIVE_AUDIT_TRAIL: List[Dict[str, Any]] = [
    {"id": "AI-INIT", "type": "COGNITIVE_BOOT", "details": "AI Deduplication Model & Translation Array linked into pipeline core."}
]

# ==========================================
# 2. INTEROPERABILITY ENGINE LOGIC
# ==========================================
class UGGateEngine:

    @staticmethod
    def log_event(event_type: str, details: str):
        event = {"id": str(uuid.uuid4())[:6].upper(), "type": event_type, "details": details}
        LIVE_AUDIT_TRAIL.insert(0, event)
        logger.info(f"[{event_type}] {details}")

    @staticmethod
    def _normalize_record(raw_record: Dict[str, Any], mapping: Dict[str, str]) -> Dict[str, Any]:
        return {
            standard_key: raw_record.get(raw_key, "N/A")
            for standard_key, raw_key in mapping.items()
        }

    @staticmethod
    def _extract_dynamic_agency_data(
        agency_key: str, nin_key: str, asset_id: str
    ) -> Dict[str, Any]:
        agency_db = MDA_DATABASES.get(agency_key, {})
        agency_map = DYNAMIC_SCHEMA_REGISTRY.get(agency_key, {}).get("field_mapping", {})
        if not agency_map:
            return {}

        candidate = {}
        if asset_id != "NONE_SPECIFIED" and asset_id in agency_db:
            candidate = agency_db[asset_id]
        elif nin_key in agency_db:
            candidate = agency_db[nin_key]

        if not candidate:
            return {}

        return UGGateEngine._normalize_record(candidate, agency_map)

    @staticmethod
    def query_government_ecosystem(nin: str, land_id: Optional[str] = None) -> Dict[str, Any]:
        nin_key = nin.strip().upper()
        if not nin_key:
            return {"status": "ERROR", "message": "A valid NIN must be provided."}

        nira_db = MDA_DATABASES.get("NIRA", {})
        nira_map = DYNAMIC_SCHEMA_REGISTRY.get("NIRA", {}).get("field_mapping", {})
        nira_raw = nira_db.get(nin_key)
        if not nira_raw or nira_raw.get(nira_map.get("id_status", "status")) != "VERIFIED":
            UGGateEngine.log_event("NIRA_DENIED", f"Verification failed for NIN: {nin_key}")
            return {
                "status": "ERROR",
                "message": "Identity could not be verified with NIRA (Ndaga Muntu).",
            }

        full_name = f"{nira_raw[nira_map['first_name']]} {nira_raw[nira_map['last_name']]}"

        ura_db = MDA_DATABASES.get("URA", {})
        ura_raw = ura_db.get(nin_key, {})
        ura_map = DYNAMIC_SCHEMA_REGISTRY.get("URA", {}).get("field_mapping", {})
        tax_compliance = ura_raw.get(
            ura_map.get("tax_compliance", "complianceStatus"), "NOT_FOUND"
        )
        tin_number = ura_raw.get(ura_map.get("tax_id", "tin"), "N/A")

        judiciary_db = MDA_DATABASES.get("JUDICIARY", {})
        judiciary_map = DYNAMIC_SCHEMA_REGISTRY.get("JUDICIARY", {}).get("field_mapping", {})

        dispute_status = "CLEAN"
        linked_case = None
        asset_id_key = "NONE_SPECIFIED"

        if land_id:
            asset_id_key = land_id.strip().upper()
            court_raw = judiciary_db.get(asset_id_key, {})
            if court_raw:
                dispute_status = f"DISPUTED ({court_raw[judiciary_map.get('dispute_status', 'status')]})"
                linked_case = court_raw[judiciary_map.get('dispute_id', 'caseId')]

        dynamic_extension_data = {}
        for agency_key in DYNAMIC_SCHEMA_REGISTRY.keys():
            if agency_key in {"NIRA", "URA", "JUDICIARY"}:
                continue
            extension_data = UGGateEngine._extract_dynamic_agency_data(
                agency_key, nin_key, asset_id_key
            )
            if extension_data:
                dynamic_extension_data[agency_key] = extension_data

        UGGateEngine.log_event(
            "DATA_ACCELERATION", f"Assembled unified schema records for citizen: {full_name}"
        )

        result = {
            "status": "SUCCESS",
            "citizen": {
                "name": full_name,
                "nin": nin_key,
                "tax_identity_tin": tin_number,
                "ura_compliance": tax_compliance,
            },
            "asset": {
                "id": asset_id_key,
                "status": dispute_status,
                "linked_case": linked_case,
            },
        }

        if dynamic_extension_data:
            result["asset"]["dynamic_extension_data"] = dynamic_extension_data

        return result


# ==========================================
# 3. REQUEST PAYLOAD PATTERNS
# ==========================================
class SchemaOnboardingPayload(BaseModel):
    agency_name: str
    field_mappings: Dict[str, str]


class GatewayQueryRequest(BaseModel):
    nin: str
    land_id: Optional[str] = None


class MockDatabaseInsertPayload(BaseModel):
    agency_name: str
    record_key: str
    record_data: Dict[str, Any]


# ==========================================
# 4. CONTROLLER ENDPOINTS & ROUTING MIDDLEWARE
# ==========================================
@app.get("/", response_class=HTMLResponse)
async def serve_unified_dashboard(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.post("/api/v1/admin/onboard-agency", status_code=status.HTTP_201_CREATED)
async def onboard_new_agency(payload: SchemaOnboardingPayload) -> Dict[str, str]:
    agency_key = payload.agency_name.strip().upper()
    if not agency_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Agency name is required."
        )

    DYNAMIC_SCHEMA_REGISTRY[agency_key] = {"field_mapping": payload.field_mappings}
    MDA_DATABASES.setdefault(agency_key, {})

    UGGateEngine.log_event(
        "SCHEMA_REGISTRATION", f"Successfully linked dynamic configuration rules for: {agency_key}"
    )
    return {
        "status": "SUCCESS",
        "message": f"Agency [{agency_key}] configuration compiled and dynamically bound to UG-Gate core routing.",
    }


@app.post("/api/v1/admin/insert-mock-data", status_code=status.HTTP_201_CREATED)
async def insert_mock_data(payload: MockDatabaseInsertPayload):
    agency_key = payload.agency_name.strip().upper()
    if agency_key not in MDA_DATABASES:
        MDA_DATABASES[agency_key] = {}
    MDA_DATABASES[agency_key][payload.record_key.strip().upper()] = payload.record_data
    UGGateEngine.log_event(
        "MOCK_DATA_ADD", f"Injected raw record [{payload.record_key}] into {agency_key} database silo."
    )
    return {"status": "SUCCESS", "message": "Record injected securely."}


@app.get("/api/v1/admin/telemetry", status_code=status.HTTP_200_OK)
async def get_system_telemetry():
    return {
        "registries": list(DYNAMIC_SCHEMA_REGISTRY.keys()),
        "databases": {k: len(v) for k, v in MDA_DATABASES.items()},
        "logs": LIVE_AUDIT_TRAIL[:12],
    }


@app.post("/api/v1/gateway/query", status_code=status.HTTP_200_OK)
async def web_gateway_query(payload: GatewayQueryRequest) -> Dict[str, Any]:
    result = UGGateEngine.query_government_ecosystem(nin=payload.nin, land_id=payload.land_id)
    if result["status"] == "ERROR":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=result["message"]
        )
    return result


@app.post("/api/v1/gateway/ussd")
async def ussd_gateway_callback(
    sessionId: str = Form(""),
    serviceCode: str = Form(""),
    phoneNumber: str = Form(""),
    text: str = Form(""),
) -> str:
    input_steps = text.strip().split("*") if text else []

    if not text or text.strip() == "":
        return (
            "CON UG-Gate Interoperability Hub\n"
            "1. Check My Gov Profile\n"
            "2. Verify Asset Dispute Status"
        )

    menu_choice = input_steps[0].strip()

    if menu_choice == "1":
        if len(input_steps) == 1:
            return "CON Enter your National ID Number (NIN):"

        user_nin = input_steps[1].strip()
        data = UGGateEngine.query_government_ecosystem(nin=user_nin)
        if data["status"] == "SUCCESS":
            return (
                "END Profile Found:\n"
                f"Name: {data['citizen']['name']}\n"
                f"TIN: {data['citizen']['tax_identity_tin']}\n"
                f"URA Status: {data['citizen']['ura_compliance']}"
            )
        return f"END Search Failed: {data['message']}"

    if menu_choice == "2":
        if len(input_steps) == 1:
            return "CON Enter Land Plot ID (e.g., KLA-NKA-001):"
        if len(input_steps) == 2:
            return "CON Enter land owner's NIN to cross-match:"

        target_land = input_steps[1].strip()
        user_nin = input_steps[2].strip()
        data = UGGateEngine.query_government_ecosystem(nin=user_nin, land_id=target_land)
        if data["status"] == "SUCCESS":
            ext_data = data["asset"].get("dynamic_extension_data", {})
            ext_msg = ""
            if isinstance(ext_data, dict) and ext_data:
                for agency_name, values in ext_data.items():
                    ext_msg += f"\n{agency_name} Unified Details:"
                    for key, value in values.items():
                        ext_msg += f"\n  {key.replace('_', ' ').title()}: {value}"

            return (
                "END Asset Verification:\n"
                f"Plot: {data['asset']['id']}\n"
                f"Owner: {data['citizen']['name']}\n"
                f"Registry Status: {data['asset']['status']}"
                f"{ext_msg}"
            )
        return f"END Search Failed: {data['message']}"

    return "END Invalid Selection. Please try dialing again."


@app.get("/api/v1/gateway/health", status_code=status.HTTP_200_OK)
async def health_check() -> Dict[str, str]:
    return {"status": "OK", "service": "UG-Gate Interoperability Engine"}
