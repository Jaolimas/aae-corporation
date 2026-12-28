"""Armazenamento de arquivos por projeto: disco local ou S3 compatível."""
import hashlib
import io
import os
import re
import unicodedata
import uuid
import zipfile
from functools import lru_cache
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import get_settings
from .db.models import ProjectAsset

EXP = "visualization/architectural-experience"
FOLDERS = ["client", "briefing", "site-analysis", "architecture", "engineering", "interiors", "bim",
           "visualization/exterior", "visualization/interior", "visualization/renders",
           *[f"{EXP}/{x}" for x in ("source-models", "floorplans", "3d-models", "scenes", "materials",
             "interiors/modern-luxury", "interiors/contemporary-black", "interiors/organic-luxury",
             "interiors/minimalist-premium", "interiors/signature-residence", "textures", "renders", "animations",
             "exports", "reports", "experience-build")],
           "costs", "construction", "documents", "approvals", "reports", "revisions", "audit"]

# extensão -> (tipo de mídia, verificação do conteúdo)
_text = lambda b: b"\x00" not in b[:4096]
TYPES = {
    "pdf": ("application/pdf", lambda b: b[:5] == b"%PDF-"),
    "png": ("image/png", lambda b: b[:8] == b"\x89PNG\r\n\x1a\n"),
    "jpg": ("image/jpeg", lambda b: b[:3] == b"\xff\xd8\xff"),
    "jpeg": ("image/jpeg", lambda b: b[:3] == b"\xff\xd8\xff"),
    "webp": ("image/webp", lambda b: b[:4] == b"RIFF" and b[8:12] == b"WEBP"),
    "ifc": ("application/x-step", lambda b: b.lstrip()[:13] == b"ISO-10303-21;"),
    "glb": ("model/gltf-binary", lambda b: b[:4] == b"glTF"),
    "json": ("application/json", _text), "csv": ("text/csv", _text), "txt": ("text/plain", _text), "md": ("text/markdown", _text),
    "dwg": ("application/acad", lambda b: b[:2] == b"AC"),
    "dxf": ("application/dxf", lambda b: True),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", lambda b: b[:2] == b"PK"),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", lambda b: b[:2] == b"PK"),
    "svg": ("image/svg+xml", _text), "zip": ("application/zip", lambda b: b[:2] == b"PK"),
}
UPLOADABLE = set(TYPES) - {"svg", "zip"}  # SVG pode conter script; zip esconde conteúdo


class FileRejected(ValueError):
    pass


class LocalStore:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def _path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        if not p.is_relative_to(self.root):
            raise FileRejected("Caminho inválido.")
        return p

    def put(self, key: str, data: bytes) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, p)

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def keys(self):
        for p in self.root.rglob("*"):
            if p.is_file() and p.name != ".gitkeep":
                yield p.relative_to(self.root).as_posix()


class S3Store:
    def __init__(self, bucket: str, endpoint: str | None):
        import boto3
        self.bucket, self.s3 = bucket, boto3.client("s3", endpoint_url=endpoint or None)

    def put(self, key, data):
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=data)

    def get(self, key):
        return self.s3.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def exists(self, key):
        from botocore.exceptions import ClientError
        try:
            self.s3.head_object(Bucket=self.bucket, Key=key)
            return True
        except ClientError as e:
            if e.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return False
            raise

    def keys(self):
        for page in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.bucket):
            for o in page.get("Contents", []):
                yield o["Key"]


@lru_cache
def store():
    s = get_settings()
    if s.storage_backend == "s3":
        if not s.s3_bucket:
            raise RuntimeError("STORAGE_BACKEND=s3 exige S3_BUCKET.")
        return S3Store(s.s3_bucket, s.s3_endpoint_url)
    s.storage_path.mkdir(parents=True, exist_ok=True)
    return LocalStore(s.storage_path)


def safe_name(name: str) -> str:
    name = unicodedata.normalize("NFKD", name.replace("\\", "/").rsplit("/", 1)[-1]).encode("ascii", "ignore").decode()
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.")
    if not name or "." not in name:
        raise FileRejected("O arquivo precisa de nome e extensão.")
    return name[-150:]


def slugify(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:120] or "documento"


def save_asset(db: Session, project_id: uuid.UUID, folder: str, name: str, data: bytes, user_id=None,
               status="draft", internal=False) -> ProjectAsset:
    if folder not in FOLDERS:
        raise FileRejected("Pasta desconhecida.")
    name = safe_name(name)
    stem, ext = name.rsplit(".", 1)
    ext = ext.lower()
    name = f"{stem}.{ext}"
    if ext not in (TYPES if internal else UPLOADABLE):
        raise FileRejected(f"Tipo de arquivo .{ext} não aceito. Aceitos: {', '.join(sorted(UPLOADABLE))}.")
    if not data:
        raise FileRejected("O arquivo está vazio.")
    if len(data) > get_settings().max_upload_mb * 1024 * 1024:
        raise FileRejected(f"O arquivo passa do limite de {get_settings().max_upload_mb} MB.")
    media, check = TYPES[ext]
    if not check(data):
        raise FileRejected(f"O conteúdo não corresponde a um arquivo .{ext}.")
    db.execute(select(func.pg_advisory_xact_lock(func.hashtext(f"{project_id}/{folder}/{name.lower()}"))))
    version = (db.scalar(select(func.max(ProjectAsset.version)).where(
        ProjectAsset.project_id == project_id, ProjectAsset.folder == folder, func.lower(ProjectAsset.name) == name.lower())) or 0) + 1
    while store().exists(key := f"{project_id}/{folder}/{stem}.v{version}.{ext}"):  # nunca grava por cima de outro arquivo
        version += 1
    store().put(key, data)
    a = ProjectAsset(project_id=project_id, folder=folder, name=name, version=version, storage_key=key, media_type=media,
                     size=len(data), sha256=hashlib.sha256(data).hexdigest(), uploaded_by=user_id, status=status)
    db.add(a)
    db.flush()
    return a


def zip_bytes(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()
