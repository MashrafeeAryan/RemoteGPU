import ipaddress
import subprocess

from remotegpu.errors import RemoteGpuError
from remotegpu.inputs import host


def generate_certificate(directory, address):
    address = host(address)
    try:
        ipaddress.ip_address(address)
        subject = f"IP:{address}"
    except ValueError:
        subject = f"DNS:{address}"

    certificate = directory / "pool.pem"
    key = directory / "pool-key.pem"
    try:
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:3072", "-nodes", "-sha256",
            "-days", "365", "-subj", "/CN=RemoteGPU Pool",
            "-addext", f"subjectAltName={subject}",
            "-addext", "basicConstraints=critical,CA:FALSE",
            "-addext", "keyUsage=critical,digitalSignature,keyEncipherment",
            "-addext", "extendedKeyUsage=serverAuth",
            "-out", str(certificate), "-keyout", str(key),
        ], check=True, capture_output=True)
        key.chmod(0o600)
    except (OSError, subprocess.CalledProcessError) as error:
        raise RemoteGpuError("OpenSSL could not create the pool certificate.") from error
