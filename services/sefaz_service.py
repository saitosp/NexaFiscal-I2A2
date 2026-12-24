"""
SEFAZ Integration Service
Gerencia integração com portais da SEFAZ usando certificado digital A1.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime
from typing import Any, Dict, Tuple

from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from database.repository import CredentialRepository

_MAGIC_V2 = b"NF2"
_SALT_LEN = 16
_NONCE_LEN = 12
_PBKDF2_ITERATIONS = 600_000


class SefazService:
    """Serviço para gerenciamento seguro de certificados digitais A1 (SEFAZ)."""

    @staticmethod
    def _get_master_key() -> bytes:
        master_key = os.getenv("SEFAZ_CERT_MASTER_KEY")
        if not master_key or len(master_key) < 32:
            raise ValueError(
                "SEFAZ_CERT_MASTER_KEY deve estar configurada no ambiente com pelo menos 32 caracteres aleatórios."
            )
        return master_key.encode("utf-8")

    @staticmethod
    def _derive_key(master_key: bytes, salt: bytes) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=_PBKDF2_ITERATIONS,
            backend=default_backend(),
        )
        return kdf.derive(master_key)

    @staticmethod
    def _encrypt_data(data: bytes) -> bytes:
        """Criptografa bytes com AES-256-GCM usando salt aleatório por registro e nonce de 12 bytes."""
        master_key = SefazService._get_master_key()
        salt = os.urandom(_SALT_LEN)
        nonce = os.urandom(_NONCE_LEN)
        key = SefazService._derive_key(master_key, salt)
        ciphertext_with_tag = AESGCM(key).encrypt(nonce, data, None)
        return _MAGIC_V2 + salt + nonce + ciphertext_with_tag

    @staticmethod
    def _decrypt_data(encrypted_data: bytes) -> bytes:
        """Descriptografa payload AES-256-GCM gerado por _encrypt_data."""
        if not isinstance(encrypted_data, (bytes, bytearray)):
            raise ValueError("Payload criptografado inválido.")
        if not encrypted_data.startswith(_MAGIC_V2):
            raise ValueError("Formato de payload criptografado não suportado.")

        offset = len(_MAGIC_V2)
        salt = bytes(encrypted_data[offset : offset + _SALT_LEN])
        offset += _SALT_LEN
        nonce = bytes(encrypted_data[offset : offset + _NONCE_LEN])
        offset += _NONCE_LEN
        ciphertext_with_tag = bytes(encrypted_data[offset:])

        master_key = SefazService._get_master_key()
        key = SefazService._derive_key(master_key, salt)
        return AESGCM(key).decrypt(nonce, ciphertext_with_tag, None)

    @staticmethod
    def _hash_password(password: str) -> str:
        """Gera hash PBKDF2-HMAC-SHA256 com salt aleatório por certificado."""
        salt = os.urandom(_SALT_LEN)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
        return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"

    @staticmethod
    def _verify_password(password: str, stored_hash: str) -> bool:
        """Verifica senha em tempo constante contra hash PBKDF2 com salt."""
        if not stored_hash or not stored_hash.startswith("pbkdf2_sha256$"):
            return False
        try:
            _, iter_str, salt_hex, expected_hex = stored_hash.split("$", 3)
            iterations = int(iter_str)
            salt = bytes.fromhex(salt_hex)
            expected = bytes.fromhex(expected_hex)
        except (ValueError, TypeError):
            return False
        computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(computed, expected)

    @staticmethod
    def process_certificate(
        certificate_file: bytes,
        password: str,
        name: str,
        environment: str = "homologation",
    ) -> Dict[str, Any]:
        """Processa e armazena certificado digital A1 (PKCS#12) criptografado."""
        try:
            from cryptography.hazmat.primitives.serialization import pkcs12

            private_key, certificate, _additional_certs = pkcs12.load_key_and_certificates(
                certificate_file,
                password.encode("utf-8"),
                backend=default_backend(),
            )
            if private_key is None or certificate is None:
                raise ValueError("Arquivo PKCS#12 não contém certificado e chave privada válidos.")

            subject = certificate.subject.rfc4514_string()
            issuer = certificate.issuer.rfc4514_string()
            valid_from = certificate.not_valid_before_utc
            valid_until = certificate.not_valid_after_utc

            now = datetime.now(valid_until.tzinfo)
            if now > valid_until:
                raise ValueError("Certificado expirado")

            private_key_pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
            cert_pem = certificate.public_bytes(serialization.Encoding.PEM)

            encrypted_private_key = SefazService._encrypt_data(private_key_pem)
            encrypted_certificate = SefazService._encrypt_data(cert_pem)
            password_hash = SefazService._hash_password(password)

            credential = CredentialRepository.create(
                name=name,
                credential_type="sefaz_certificate_a1",
                certificate_data=encrypted_certificate,
                private_key_data=encrypted_private_key,
                password_hash=password_hash,
                expires_at=valid_until,
                environment=environment,
                meta_info={
                    "subject": subject,
                    "issuer": issuer,
                    "valid_from": valid_from.isoformat(),
                    "valid_until": valid_until.isoformat(),
                    "serial_number": str(certificate.serial_number),
                },
            )

            return {
                "credential_id": credential.id,
                "name": name,
                "subject": subject,
                "issuer": issuer,
                "valid_from": valid_from.isoformat(),
                "valid_until": valid_until.isoformat(),
                "environment": environment,
            }
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f"Erro ao processar certificado: {str(e)}") from e

    @staticmethod
    def get_certificate_data(credential_id: int, password: str) -> Tuple[bytes, bytes]:
        """Recupera certificado e chave privada descriptografados após validação em tempo constante."""
        credential = CredentialRepository.get_by_id(credential_id)
        if not credential:
            raise ValueError("Credencial não encontrada")

        if not SefazService._verify_password(password, credential.password_hash or ""):
            raise ValueError("Senha incorreta")

        if credential.expires_at and datetime.now(credential.expires_at.tzinfo) > credential.expires_at:
            raise ValueError("Certificado expirado")

        certificate_pem = SefazService._decrypt_data(credential.certificate_data)
        private_key_pem = SefazService._decrypt_data(credential.private_key_data)
        return certificate_pem, private_key_pem

    @staticmethod
    def list_certificates() -> list:
        """Lista certificados cadastrados usando a coluna meta_info do modelo Credential."""
        credentials = CredentialRepository.get_all(credential_type="sefaz_certificate_a1")
        result = []
        for cred in credentials:
            info = cred.meta_info if isinstance(cred.meta_info, dict) else {}
            result.append(
                {
                    "id": cred.id,
                    "name": cred.name,
                    "environment": cred.environment,
                    "is_active": cred.is_active,
                    "valid_from": info.get("valid_from"),
                    "valid_until": info.get("valid_until"),
                    "subject": info.get("subject"),
                    "created_at": cred.created_at.isoformat() if cred.created_at else None,
                }
            )
        return result

    @staticmethod
    def delete_certificate(credential_id: int) -> bool:
        return CredentialRepository.delete(credential_id)

    @staticmethod
    def test_certificate(credential_id: int, password: str) -> Dict[str, Any]:
        """Testa se um certificado pode ser descriptografado e carregado."""
        try:
            cert_pem, _key_pem = SefazService.get_certificate_data(credential_id, password)
            cert = x509.load_pem_x509_certificate(cert_pem, default_backend())
            now = datetime.now(cert.not_valid_after_utc.tzinfo)
            days_until_expiry = (cert.not_valid_after_utc - now).days

            return {
                "valid": True,
                "message": "Certificado válido e pronto para uso",
                "details": {
                    "subject": cert.subject.rfc4514_string(),
                    "issuer": cert.issuer.rfc4514_string(),
                    "valid_from": cert.not_valid_before_utc.isoformat(),
                    "valid_until": cert.not_valid_after_utc.isoformat(),
                    "days_until_expiry": days_until_expiry,
                },
            }
        except Exception as e:
            return {"valid": False, "message": str(e), "details": {}}
