import logging
import os
import re
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from sqlalchemy import func, select as sa_select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_current_user
from db import get_db
from models.position import AssetType
from models.user import User
from api.portfolio import invalidate_portfolio_cache
from api.validation import BookingDate
from constants.limits import RL_READ, RL_WRITE
from services.import_service import (
    MARKET_PRICED_TYPES,
    ImportPreview,
    analyze_csv_structure,
    yahoo_symbol_for,
    add_preview_warnings,
    confirm_import,
    decode_csv_bytes,
    parse_csv,
)
from services import cache_service
from services import symbol_resolver_service
from services.recalculate_service import recalculate_all_positions
from services.snapshot_trigger import trigger_snapshot_regen
from api.auth import limiter

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/import", tags=["import"])

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".csv"}
UPLOAD_DIR = "/app/data/imports"


def _get_extension(filename: str) -> str:
    return ("." + filename.rsplit(".", 1)[-1]).lower() if "." in filename else ""


@router.post("/parse", response_model=ImportPreview)
@limiter.limit("10/minute")
async def parse_file(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Upload and parse a CSV file into an ImportPreview."""
    ext = _get_extension(file.filename or "")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Nur CSV-Dateien erlaubt")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="Datei zu gross (max. 10 MB)")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Datei ist leer")

    try:
        return add_preview_warnings(await parse_csv(content, file.filename, db, user_id=user.id))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"File parsing failed for {file.filename}: {e}", exc_info=True)
        raise HTTPException(status_code=502, detail="Verarbeitung fehlgeschlagen")


class CsvRemapRequest(BaseModel):
    mapping: dict[str, str]


@router.post("/parse-csv-remap", response_model=ImportPreview)
@limiter.limit("10/minute")
async def parse_csv_remap(
    request: Request,
    file: UploadFile = File(...),
    mapping: str = "",
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Re-parse a CSV file with a user-specified column mapping."""
    import json as json_mod

    ext = _get_extension(file.filename or "")
    if ext != ".csv":
        raise HTTPException(status_code=400, detail="Nur CSV-Dateien erlaubt")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="Datei zu gross (max. 10 MB)")

    try:
        user_mapping = json_mod.loads(mapping) if mapping else None
    except json_mod.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Ungültiges Mapping-JSON")

    try:
        return add_preview_warnings(
            await parse_csv(content, file.filename, db, user_mapping=user_mapping, user_id=user.id)
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


class ImportTransaction(BaseModel):
    """Typed model for a single import transaction."""
    position_id: str | None = None
    type: str = Field(max_length=30)
    date: BookingDate
    shares: float = Field(default=0, ge=0)
    price_per_share: float = Field(default=0, ge=0)
    currency: str = Field(default="CHF", max_length=10)
    fx_rate_to_chf: float = Field(default=1.0, ge=0)
    fees_chf: float = Field(default=0, ge=0)
    taxes_chf: float = Field(default=0, ge=0)
    total_chf: float = Field(default=0, ge=0)
    notes: str | None = Field(default=None, max_length=500)
    order_id: str | None = Field(default=None, max_length=100)
    isin: str | None = Field(default=None, max_length=20)
    ticker: str | None = Field(default=None, max_length=30)
    import_source: str | None = Field(default=None, max_length=50)
    import_batch_id: str | None = Field(default=None, max_length=50)
    raw_symbol: str | None = Field(default=None, max_length=50)
    gross_amount: float | None = Field(default=None, ge=0)
    tax_amount: float | None = Field(default=None, ge=0)
    # Aus der Vorschau: total_chf steht schon in CHF (Spalte «Total CHF»).
    total_in_chf: bool = False
    is_duplicate: bool = False
    force_import: bool = False
    is_new_position: bool = False


class ImportNewPosition(BaseModel):
    """Typed model for a new position created during import."""
    # suggested_type gegen den Enum validieren statt gegen einen freien String:
    # ein Tippfehler buchte sonst still eine Aktie (confirm_import faellt bei
    # unbekanntem Wert auf stock zurueck). Der Enum bleibt automatisch mit neuen
    # Assetklassen in Sync. ``use_enum_values`` + ``validate_default`` halten das
    # model_dump()-Dict, das confirm_import konsumiert, in BEIDEN Pfaden (gesetzt
    # wie Default) bei plain Strings.
    model_config = ConfigDict(use_enum_values=True, validate_default=True)

    ticker: str = Field(max_length=30)
    name: str = Field(max_length=200)
    key: str | None = Field(default=None, max_length=50)
    suggested_type: AssetType = AssetType.stock
    price_source: str = Field(default="yahoo", max_length=20)
    currency: str = Field(default="CHF", max_length=10)
    isin: str | None = Field(default=None, max_length=20)
    yfinance_ticker: str | None = Field(default=None, max_length=30)
    coingecko_id: str | None = Field(default=None, max_length=50)
    bucket_id: str | None = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def _ticker_for_priced_types(self) -> "ImportNewPosition":
        # Der Anzeige-Ticker kommt aus der Broker-Datei und darf Leer- und
        # Sonderzeichen tragen (IBKR «BRK B»): der Nutzer kann ihn im Wizard
        # nicht ändern, ein 422 liesse den ganzen Import scheitern. Nur leer
        # oder mit Steuerzeichen ist er nie gültig. Als Yahoo-Symbol speichert
        # confirm_import nur einen gültigen Markt-Ticker (yahoo_symbol_for).
        suggested_type = getattr(self.suggested_type, "value", self.suggested_type)
        if suggested_type in MARKET_PRICED_TYPES:
            if not self.ticker.strip() or _CONTROL_CHARS_RE.search(self.ticker):
                raise ValueError("Ungültiger Ticker: leer oder mit Steuerzeichen")
        return self


class ImportFxTransaction(BaseModel):
    """Typed model for a forex transaction from import."""
    date: BookingDate
    currency_from: str = Field(max_length=10)
    currency_to: str = Field(max_length=10)
    amount_from: float = Field(ge=0)
    amount_to: float = Field(ge=0)
    rate: float = Field(ge=0)
    order_id: str | None = Field(default=None, max_length=100)
    import_batch_id: str | None = Field(default=None, max_length=50)


class ConfirmRequest(BaseModel):
    transactions: list[ImportTransaction] = Field(max_length=5000)
    new_positions: list[ImportNewPosition] = Field(default=[], max_length=500)
    fx_transactions: list[ImportFxTransaction] = Field(default=[], max_length=5000)


class ResolveSymbolItem(BaseModel):
    """Neue Position aus der Vorschau, deren Yahoo-Symbol geprüft wird."""
    key: str = Field(max_length=50)
    # Freitext wie bei /confirm: Ein «BRK B» soll nicht den ganzen Aufruf ablehnen.
    ticker: str = Field(max_length=30)
    isin: str | None = Field(default=None, max_length=20)
    currency: str = Field(max_length=10)
    name: str | None = Field(default=None, max_length=200)


class ResolveSymbolsRequest(BaseModel):
    positions: list[ResolveSymbolItem] = Field(min_length=1, max_length=10)


async def resolve_import_symbols(db: AsyncSession, user_id: uuid.UUID, data: ResolveSymbolsRequest) -> list[dict]:
    """Gemeinsame Logik von /import/resolve-symbols, intern und extern."""
    queries = [
        symbol_resolver_service.SymbolQuery(yahoo_symbol_for(p.ticker) or p.ticker, p.isin, p.currency, p.name)
        for p in data.positions
    ]
    async with symbol_resolver_service.user_slot(db, user_id):
        results = await symbol_resolver_service.resolve_symbols(db, queries)
    return [{"key": p.key, **result} for p, result in zip(data.positions, results)]


@router.post("/resolve-symbols")
@limiter.limit(RL_WRITE)
async def resolve_symbols_route(
    request: Request, data: ResolveSymbolsRequest,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
) -> list[dict]:
    """Prüft die Yahoo-Symbole neuer Positionen vor dem Import. Schreibt nichts."""
    return await resolve_import_symbols(db, user.id, data)


@router.post("/confirm", status_code=201)
@limiter.limit("3/minute")
async def confirm(request: Request, data: ConfirmRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Confirm and bulk-insert parsed transactions."""
    try:
        # Convert typed Pydantic models to dicts for confirm_import
        txn_dicts = [t.model_dump(exclude_none=True) for t in data.transactions]
        pos_dicts = [p.model_dump(exclude_none=True) for p in data.new_positions]
        fx_dicts = [f.model_dump(exclude_none=True) for f in data.fx_transactions]
        result = await confirm_import(
            txn_dicts, pos_dicts, db, user.id,
            fx_transactions=fx_dicts,
        )
        # Recalculate all positions from transaction history to ensure correct cost_basis_chf
        recalc_results = await recalculate_all_positions(db, user_id=user.id)
        recalc_count = len([r for r in recalc_results if "error" not in r])
        result["recalculated_positions"] = recalc_count
        logger.info(f"Recalculated {recalc_count} positions after import for user {user.id}")

        # Snapshots nur neu rechnen, wenn Buchungen dazukamen. trigger_snapshot_regen
        # verhindert parallele Läufe je Nutzer: ein direkt gestarteter Task tat das
        # nicht, und der ältere Lauf konnte die Snapshots des neueren überschreiben.
        if result.get("created_transactions", 0) > 0:
            oldest = min(
                (t.date for t in data.transactions if t.force_import or not t.is_duplicate),
                default=None,
            )
            trigger_snapshot_regen(user.id, oldest)
        # Neue Positionen sofort mit Kurs, Namen und Historie versorgen: Ausserhalb
        # des Abruf-Fensters (abends, Wochenende) blieben sie sonst bis zum naechsten
        # Morgen ohne Kurs.
        if result.get("created_positions", 0) > 0 or result.get("created_transactions", 0) > 0:
            cache_service.trigger_import_price_seed(user.id)
        invalidate_portfolio_cache(str(user.id))
        return result
    except HTTPException:
        # Limits und laufender Import (400/409) aus confirm_import durchreichen.
        raise
    except Exception as e:
        logger.error(f"Import confirmation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Import fehlgeschlagen")


# --- CSV Analysis Endpoint ---


@router.post("/analyze")
@limiter.limit("10/minute")
async def analyze_csv(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Analyze CSV structure: encoding, delimiter, headers, broker detection."""
    ext = _get_extension(file.filename or "")
    if ext != ".csv":
        raise HTTPException(400, "Nur CSV-Dateien erlaubt")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "Datei zu gross (max. 10 MB)")
    if not content:
        raise HTTPException(400, "Datei ist leer")

    try:
        return await analyze_csv_structure(content, file.filename or "", db, user.id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"CSV analysis failed for {file.filename}: {e}", exc_info=True)
        raise HTTPException(status_code=502, detail="Analyse fehlgeschlagen")


# --- Parse with User Mapping ---


# Ein Mapping hat einen Eintrag je Spalte bzw. je Typ-Wert der Datei. Ohne Grenze
# liess sich ein Profil mit Megabytes füllen, das jede Profilliste mitliefert.
_MappingText = Annotated[str, StringConstraints(max_length=200)]
ImportMapping = Annotated[dict[_MappingText, _MappingText], Field(max_length=100)]


class ParseWithMappingRequest(BaseModel):
    upload_id: str
    column_mapping: ImportMapping  # OpenFolio field -> CSV column name
    type_mapping: ImportMapping    # CSV type value -> OpenFolio type
    date_format: str = "DD-MM-YYYY HH:MM:SS"
    has_forex_pairs: bool = False
    aggregate_partial_fills: bool = True
    profile_id: str | None = None  # Load mapping from saved profile instead
    broker_defaults: dict | None = None  # {"ticker": "BTC-USD", "asset_class": "crypto", "fx_rate": 1.0}
    total_chf_formula: str = "standard"  # "standard" or "net_amount_plus_fees"


@router.post("/parse-with-mapping", response_model=ImportPreview)
@limiter.limit("10/minute")
async def parse_with_mapping(
    request: Request,
    data: ParseWithMappingRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Parse a previously uploaded CSV using explicit column and type mappings."""
    # Validate upload_id is a valid UUID to prevent path traversal
    try:
        uuid.UUID(data.upload_id)
    except ValueError:
        raise HTTPException(400, "Ungültige Upload-ID")

    # Load file from temp storage
    user_dir = os.path.join(UPLOAD_DIR, str(user.id))
    filepath = os.path.join(user_dir, f"{data.upload_id}.csv")

    # Verify resolved path stays within expected directory
    real_path = os.path.realpath(filepath)
    real_user_dir = os.path.realpath(user_dir)
    if not real_path.startswith(real_user_dir + os.sep):
        raise HTTPException(400, "Ungültige Upload-ID")

    if not os.path.exists(filepath):
        raise HTTPException(404, "Upload nicht gefunden. Bitte CSV erneut hochladen.")

    with open(filepath, "rb") as f:
        content = f.read()

    # If profile_id is provided, load mappings from profile
    column_mapping = data.column_mapping
    type_mapping = data.type_mapping
    date_format = data.date_format
    if data.profile_id:
        from models.import_profile import ImportProfile
        try:
            profile_uuid = uuid.UUID(data.profile_id)
        except ValueError:
            raise HTTPException(status_code=422, detail="Ungültige Profil-ID")
        profile = await db.get(ImportProfile, profile_uuid)
        if profile and profile.user_id == user.id:
            column_mapping = profile.column_mapping
            type_mapping = profile.type_mapping
            if profile.date_format:
                date_format = profile.date_format

    if data.has_forex_pairs:
        # Use Swissquote parser for Forex pair handling
        # Detect encoding first
        text, _encoding = decode_csv_bytes(content)
        if text is None:
            raise HTTPException(422, "Encoding nicht erkennbar")

        from services.swissquote_parser import is_swissquote_csv, parse_swissquote_csv
        import csv as csv_mod, io
        reader = csv_mod.reader(io.StringIO(text), delimiter=";")
        first_row = next(reader, None)
        if first_row and is_swissquote_csv([h.strip() for h in first_row]):
            try:
                return add_preview_warnings(
                    await parse_swissquote_csv(text, f"upload_{data.upload_id}", db, user_id=user.id)
                )
            except Exception as e:
                raise HTTPException(422, str(e))

    # Generic CSV parsing with explicit mapping
    try:
        return add_preview_warnings(
            await parse_csv(
                content, f"upload_{data.upload_id}.csv", db,
                user_mapping=column_mapping,
                user_id=user.id,
                type_mapping=type_mapping,
                broker_defaults=data.broker_defaults,
                total_chf_formula=data.total_chf_formula,
                date_format=date_format,
            )
        )
    except ValueError as e:
        raise HTTPException(422, str(e))


# --- Import Profile CRUD ---


class ProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    column_mapping: ImportMapping
    type_mapping: ImportMapping
    delimiter: str = Field(default=",", max_length=1)
    encoding: str = Field(default="utf-8", max_length=20)
    # Spalte import_profiles.date_format ist String(30).
    date_format: str = Field(default="DD-MM-YYYY HH:MM:SS", max_length=30)
    decimal_separator: str = Field(default=".", max_length=1)
    has_forex_pairs: bool = False
    aggregate_partial_fills: bool = True


@router.get("/profiles")
@limiter.limit(RL_READ)
async def list_profiles(request: Request, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from models.import_profile import ImportProfile
    result = await db.execute(
        sa_select(ImportProfile).where(ImportProfile.user_id == user.id).order_by(ImportProfile.name)
    )
    profiles = result.scalars().all()
    return [
        {
            "id": str(p.id),
            "name": p.name,
            "column_mapping": p.column_mapping,
            "type_mapping": p.type_mapping,
            "delimiter": p.delimiter,
            "encoding": p.encoding,
            "date_format": p.date_format,
            "decimal_separator": p.decimal_separator,
            "has_forex_pairs": p.has_forex_pairs,
            "aggregate_partial_fills": p.aggregate_partial_fills,
        }
        for p in profiles
    ]


@router.post("/profiles", status_code=201)
@limiter.limit("30/minute")
async def create_profile(request: Request, data: ProfileCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from models.import_profile import ImportProfile
    from constants.limits import MAX_IMPORT_PROFILES_PER_USER
    # Per-user limit
    count_result = await db.execute(
        sa_select(func.count()).select_from(ImportProfile).where(ImportProfile.user_id == user.id)
    )
    if (count_result.scalar() or 0) >= MAX_IMPORT_PROFILES_PER_USER:
        raise HTTPException(400, f"Limit erreicht (max. {MAX_IMPORT_PROFILES_PER_USER} Import-Profile)")
    profile = ImportProfile(
        user_id=user.id,
        name=data.name,
        column_mapping=data.column_mapping,
        type_mapping=data.type_mapping,
        delimiter=data.delimiter,
        encoding=data.encoding,
        date_format=data.date_format,
        decimal_separator=data.decimal_separator,
        has_forex_pairs=data.has_forex_pairs,
        aggregate_partial_fills=data.aggregate_partial_fills,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return {"id": str(profile.id), "name": profile.name}


@router.delete("/profiles/{profile_id}", status_code=204)
@limiter.limit("30/minute")
async def delete_profile(request: Request, profile_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from models.import_profile import ImportProfile
    profile = await db.get(ImportProfile, profile_id)
    if not profile or profile.user_id != user.id:
        raise HTTPException(404, "Profil nicht gefunden")
    await db.delete(profile)
    await db.commit()
