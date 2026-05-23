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
# ADVANCED COGNITIVE PROCESSING UTILITIES
# ==========================================
class AICognitiveEngine:
    
    @staticmethod
    def log_event(event_type: str, details: str):
        event = {"id": str(uuid.uuid4())[:6].upper(), "type": event_type, "details": details}
        LIVE_AUDIT_TRAIL.insert(0, event)
        logger.info(f"[{event_type}] {details}")

    @staticmethod
    def calculate_string_similarity(str1: str, str2: str) -> float:
        """Determines string similarity metrics to simulate live machine learning token matching."""
        s1 = re.sub(r'[^A-Z0-9]', '', str1.upper())
        s2 = re.sub(r'[^A-Z0-9]', '', str2.upper())
        if s1 == s2: return 1.0
        
        matches = sum(1 for char in s1 if char in s2)
        total_len = max(len(s1), len(s2))
        return float(matches / total_len) if total_len > 0 else 0.0

    @staticmethod
    def execute_predictive_risk_assessment(tax_status: str, legal_status: str) -> Dict[str, Any]:
        """Runs heuristic logic to simulate risk model indexing."""
        risk_score = 15
        flags = []
        
        if tax_status != "COMPLIANT":
            risk_score += 35
            flags.append("UNRESOLVED_TAX_LIABILITY")
        if "PENDING" in legal_status or "DISPUTED" in legal_status:
            risk_score += 45
            flags.append("ACTIVE_LITIGATION_ENCUMBRANCE")
            
        severity = "LOW"
        if risk_score > 40: severity = "MEDIUM"
        if risk_score > 70: severity = "CRITICAL"
        
        return {
            "score_rating": f"{risk_score}%",
            "threat_level": severity,
            "risk_vectors": flags if flags else ["NO_COMPLIANCE_THREAT_DETECTED"]
        }

# ==========================================
# REQUEST PAYLOAD PATTERNS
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
# ENDPOINTS AND GATEWAY ROUTING
# ==========================================
@app.get("/", response_class=HTMLResponse)
async def serve_unified_dashboard(request: Request):
    return templates.TemplateResponse(request, "index.html")

@app.get("/api/v1/admin/telemetry")
async def get_system_telemetry():
    return {
        "registries": list(DYNAMIC_SCHEMA_REGISTRY.keys()),
        "databases": {k: len(v) for k, v in MDA_DATABASES.items()},
        "logs": LIVE_AUDIT_TRAIL[:12]
    }

@app.post("/api/v1/admin/onboard-agency", status_code=status.HTTP_201_CREATED)
async def onboard_new_agency(payload: SchemaOnboardingPayload) -> Dict[str, str]:
    agency_key = payload.agency_name.strip().upper()
    DYNAMIC_SCHEMA_REGISTRY[agency_key] = {"field_mapping": payload.field_mappings}
    MDA_DATABASES.setdefault(agency_key, {})
    AICognitiveEngine.log_event("SCHEMA_REGISTRATION", f"Linked rules for: {agency_key}")
    return {"status": "SUCCESS", "message": f"Agency [{agency_key}] dynamically bound."}

@app.post("/api/v1/admin/insert-mock-data", status_code=status.HTTP_201_CREATED)
async def insert_mock_data(payload: MockDatabaseInsertPayload):
    agency_key = payload.agency_name.strip().upper()
    if agency_key not in MDA_DATABASES: MDA_DATABASES[agency_key] = {}
    MDA_DATABASES[agency_key][payload.record_key.strip().upper()] = payload.record_data
    AICognitiveEngine.log_event("MOCK_DATA_ADD", f"Injected record into {agency_key} database.")
    return {"status": "SUCCESS", "message": "Record injected."}

@app.post("/api/v1/gateway/query")
async def web_gateway_query(payload: GatewayQueryRequest) -> Dict[str, Any]:
    nin_key = payload.nin.strip().upper()
    nira_db = MDA_DATABASES.get("NIRA", {})
    
    if nin_key not in nira_db:
        raise HTTPException(status_code=400, detail="Identity could not be verified with NIRA.")
        
    nira_data = nira_db[nin_key]
    official_name = f"{nira_data['firstName']} {nira_data['lastName']}"
    
    # Run AI Cross-Agency Name Deduplication Check
    ura_data = MDA_DATABASES.get("URA", {}).get(nin_key, {})
    tax_name = ura_data.get("taxpayerName", "")
    match_confidence = AICognitiveEngine.calculate_string_similarity(official_name, tax_name)
    
    # Run Predictive Asset Threat Matrix Configuration
    land_id = payload.land_id.strip().upper() if payload.land_id else "NONE"
    court_data = MDA_DATABASES.get("JUDICIARY", {}).get(land_id, {})
    court_status = court_data.get("status", "CLEAN")
    
    ai_risk = AICognitiveEngine.execute_predictive_risk_assessment(
        tax_status=ura_data.get("complianceStatus", "NOT_FOUND"),
        legal_status=court_status
    )
    
    AICognitiveEngine.log_event("AI_DEDUPLICATION", f"Identity linked across NIRA/URA with score: {match_confidence*100}%")
    
    return {
        "status": "SUCCESS",
        "citizen": {
            "name": official_name,
            "nin": nin_key,
            "ai_cross_match_verification": {
                "matched_record_identity": tax_name,
                "confidence_interval": f"{match_confidence * 100}%",
                "identity_resolved_status": "AUTOMATICALLY_RESOLVED" if match_confidence > 0.75 else "MANUAL_REVIEW"
            }
        },
        "asset": {
            "id": land_id,
            "legal_standing": court_status,
            "predictive_ai_threat_matrix": ai_risk
        }
    }

@app.post("/api/v1/gateway/ussd")
async def ussd_gateway_callback(
    sessionId: str = Form(""),
    serviceCode: str = Form(""),
    phoneNumber: str = Form(""),
    text: str = Form("")
) -> str:
    input_steps = text.strip().split("*") if text else []
    
    # Language Selection Root Menu Router Check
    if not text or text.strip() == "":
        return (
            "CON Choose Language / Londoba Olulimi:\n"
            "1. English\n"
            "2. Oluganda"
        )
        
    lang_choice = input_steps[0].strip()
    lang = "en" if lang_choice == "1" else "lg" if lang_choice == "2" else None
    
    if not lang:
        return "END Invalid channel sequence selection. Dial *284# again."
        
    loc = LOCALIZATION_DICTIONARY[lang]
    
    # If user selected language but hasn't picked a menu function yet
    if len(input_steps) == 1:
        return loc["welcome"]
        
    menu_choice = input_steps[1].strip()
    
    if menu_choice == "1":
        if len(input_steps) == 2:
            return loc["enter_nin"]
        user_nin = input_steps[2].strip().upper()
        
        nira_db = MDA_DATABASES.get("NIRA", {})
        if user_nin not in nira_db:
            return f"{loc['fail']} Identity data not found."
            
        citizen = nira_db[user_nin]
        ura_data = MDA_DATABASES.get("URA", {}).get(user_nin, {})
        
        # Format language specific status outputs natively
        ura_status = ura_data.get("complianceStatus", "N/A")
        if lang == "lg" and ura_status == "COMPLIANT": ura_status = "MUTUKUVU (Ggulu-Kola)"
            
        return (
            f"END Profile [{lang.upper()}]:\n"
            f"Name: {citizen['firstName']} {citizen['lastName']}\n"
            f"TIN: {ura_data.get('tin', 'N/A')}\n"
            f"URA: {ura_status}"
        )
        
    if menu_choice == "2":
        if len(input_steps) == 2:
            return loc["enter_land"]
        if len(input_steps) == 3:
            return loc["enter_owner_nin"]
            
        target_land = input_steps[2].strip().upper()
        user_nin = input_steps[3].strip().upper()
        
        judiciary_data = MDA_DATABASES.get("JUDICIARY", {}).get(target_land, {})
        court_status = judiciary_data.get("status", "CLEAN")
        
        ura_data = MDA_DATABASES.get("URA", {}).get(user_nin, {})
        ai_risk = AICognitiveEngine.execute_predictive_risk_assessment(
            tax_status=ura_data.get("complianceStatus", "NOT_FOUND"),
            legal_status=court_status
        )
        
        # Translate analytical warning metrics directly into the USSD channel stream output
        alert_msg = "CLEAN / LUKALE"
        if ai_risk['threat_level'] == "CRITICAL":
            alert_msg = "WARNING: FRAUD DETECTED" if lang == "en" else "BULABIRIZI: BUBABI/MPALANA"
            
        return (
            f"END Asset Check [{lang.upper()}]:\n"
            f"Plot: {target_land}\n"
            f"Status: {court_status}\n"
            f"AI Risk Profile: {alert_msg} ({ai_risk['score_rating']})"
        )

    return "END Error. Terminated."

@app.get("/api/v1/gateway/health", status_code=status.HTTP_200_OK)
async def health_check() -> Dict[str, str]:
    return {"status": "OK", "service": "UG-Gate Cognitive AI Engine"}
