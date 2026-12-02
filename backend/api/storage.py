from __future__ import annotations

from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.core.exceptions import SuspiciousFileOperation


class VercelPrivateBlobStorage(Storage):
    """
    Django storage backend for a private Vercel Blob store.

    The database stores only the private blob pathname. Public URLs are
    deliberately disabled; application views must authorize access before
    streaming a blob to a user.
    """

    def _client(self):
        try:
            from vercel.blob import sync as blob
        except ImportError as exc:
            raise RuntimeError(
                "Install the 'vercel-blob' package to use private Vercel storage."
            ) from exc
        return blob

    @staticmethod
    def _safe_name(name: str) -> str:
        path = PurePosixPath(str(name).replace("\\\\", "/"))
        if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
            raise SuspiciousFileOperation("Invalid private blob pathname.")
        return path.as_posix()

    def _open(self, name, mode="rb"):
        if mode not in {"rb", "r"}:
            raise ValueError("Private Vercel blobs are read-only through Django file handles.")
        result = self._client().get_blob(self._safe_name(name), access="private")
        return ContentFile(result.body, name=name)

    def _save(self, name, content):
        blob = self._client()
        safe_name = self._safe_name(name)
        content.seek(0)
        uploaded = blob.put_blob(
            safe_name,
            content,
            access="private",
            content_length=content.size,
            add_random_suffix=True,
        )
        return uploaded.pathname

    def delete(self, name):
        try:
            self._client().delete_blob(self._safe_name(name), access="private")
        except self._client().BlobNotFoundError:
            return

    def exists(self, name):
        try:
            self._client().head_blob(self._safe_name(name), access="private")
            return True
        except self._client().BlobNotFoundError:
            return False

    def size(self, name):
        return self._client().head_blob(
            self._safe_name(name), access="private"
        ).size

    def url(self, name):
        raise ValueError(
            "Private SentinelAI files have no public URL. Use an authenticated download endpoint."
        )
