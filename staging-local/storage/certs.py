"""A local certificate authority and MinIO's HTTPS certificate (notice #129).

Staging refuses an S3 endpoint without https (app/config.py), so the local MinIO serves HTTPS
with a certificate from this throwaway authority; the API and the storage set-up trust it through
AWS_CA_BUNDLE and mc's CAs folder. Run by the "certs" service; does nothing if the files exist.

    /certs/ca.crt        the authority's certificate (public; what clients trust)
    /certs/public.crt    MinIO's certificate, for the names "minio" and "localhost"
    /certs/private.key   MinIO's key, readable by MinIO's user only

The authority's own key is not kept: nothing else will ever be signed with it.
"""
import datetime
import ipaddress
import os
import sys
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

OUT = Path("/certs")
MINIO_UID = 65532  # Chainguard's MinIO runs as this user


def name(common: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, "DOLAB local staging"),
                      x509.NameAttribute(NameOID.COMMON_NAME, common)])


def main() -> None:
    if (OUT / "public.crt").exists() and (OUT / "private.key").exists() and (OUT / "ca.crt").exists():
        print("certificates already made")
        return
    now = datetime.datetime.now(datetime.timezone.utc)
    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca = (
        x509.CertificateBuilder()
        .subject_name(name("DOLAB local staging CA"))
        .issuer_name(name("DOLAB local staging CA"))
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=False, content_commitment=False, key_encipherment=False,
                                     data_encipherment=False, key_agreement=False, key_cert_sign=True,
                                     crl_sign=True, encipher_only=False, decipher_only=False), critical=True)
        .sign(ca_key, hashes.SHA256())
    )
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (
        x509.CertificateBuilder()
        .subject_name(name("minio"))
        .issuer_name(ca.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=825))
        .add_extension(x509.SubjectAlternativeName([
            x509.DNSName("minio"), x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
        ]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ca.crt").write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    (OUT / "public.crt").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path = OUT / "private.key"
    fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                  serialization.NoEncryption()))
    if os.geteuid() == 0:
        os.chown(key_path, MINIO_UID, MINIO_UID)
        os.chown(OUT / "public.crt", MINIO_UID, MINIO_UID)
    print("certificates made")


if __name__ == "__main__":
    sys.exit(main())
