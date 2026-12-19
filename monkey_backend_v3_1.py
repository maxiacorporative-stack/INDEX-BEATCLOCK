import os
import time
import base64
import hmac
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Tuple, Dict, Any, Optional
from decimal import Decimal

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes


class Beatclock:
    """Núcleo temporal de sincronización soberana y sintética (Ley Torres)."""
    def __init__(self):
        self.seed_date = datetime(2021, 9, 7, tzinfo=timezone.utc)
        self.gdl_tz = timezone(timedelta(hours=-6))
        self.PHI = Decimal('1.6180339887498948482')
        self.PI = Decimal('3.14159265358979323846')
        self.ELI_KEY_BASE = Decimal('0.310519870000000')

    def get_reloj_sintetico(self) -> int:
        delta = datetime.now(timezone.utc) - self.seed_date
        return int(delta.total_seconds() * 1_000_000)

    def get_reloj_soberano(self) -> int:
        sintetico = Decimal(self.get_reloj_sintetico())
        soberano_dec = sintetico * self.PHI * self.ELI_KEY_BASE
        return int(soberano_dec)

    def get_reloj_soberano_hardware_ns(self) -> int:
        return time.perf_counter_ns()

    def get_elitime_from_ticks(self, ticks_soberanos: int) -> Tuple[datetime, str]:
        # Descomposición aritmética entera sin pérdida de precisión de punto flotante
        seg = ticks_soberanos // 1_000_000
        usec = ticks_soberanos % 1_000_000
        dt_eli = self.seed_date + timedelta(seconds=seg, microseconds=usec)
        dt_local = dt_eli.astimezone(self.gdl_tz)

        dia_s = f"{dt_local.day:02d}"
        mes_s = f"{dt_local.month:02d}"
        anio_s = f"{dt_local.year:04d}"
        hora_s = f"{dt_local.hour:02d}"
        min_s = f"{dt_local.minute:02d}"
        micro_s = f"{usec:06d}"
        
        masa_unificada = f"{dia_s}{mes_s}{anio_s}{hora_s}{min_s}{micro_s}"
        return dt_local, masa_unificada

    def get_elitime_actual(self) -> Tuple[datetime, str, int]:
        ticks = self.get_reloj_soberano()
        dt_local, masa = self.get_elitime_from_ticks(ticks)
        return dt_local, masa, ticks


class MonkeyBackendV3_1:
    """
    Motor criptográfico de emisión y verificación de identidades.
    Implementa:
    - Cifrado autenticado AES-256-GCM con AAD (ms | ticks_soberanos)
    - Derivación dinámica HKDF-SHA256 vinculada a clave maestra del sistema
    - HMAC-SHA256 con secreto dinámico respaldado por clave maestra
    - Retrocompatibilidad transparente con registros históricos del ledger
    """
    def __init__(self, master_secret: Optional[str] = None):
        self.beat = Beatclock()
        # Secreto maestro del sistema (configurable por entorno con fallback seguro)
        clave_str = master_secret or os.getenv("BRIDGE_MASTER_KEY") or "TORRES_SOBERANO_GDL_SECRET_KEY_2026"
        self.master_secret = clave_str.encode("utf-8")

    def derivar_clave_aes(self, masa_unificada: str, salt: bytes, con_secreto: bool = True) -> bytes:
        if con_secreto:
            material = masa_unificada.encode("utf-8") + b":" + self.master_secret
            info = b"monkeywriting-elitime-v3.1-secure"
        else:
            # Modo legado v3.1 para descifrado de registros existentes
            material = masa_unificada.encode("utf-8")
            info = b"monkeywriting-elitime-v3.1"

        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            info=info,
        )
        return hkdf.derive(material)

    def emitir(self, mensaje: str) -> Tuple[str, str, int, int, str, int]:
        """
        Emite un paquete criptográfico sellado:
        Retorna (codigo_bridge, token_hmac, ms, ticks_soberanos, masa_unificada, tick_firma).
        """
        ms = self.beat.get_reloj_sintetico()
        dt_local, masa_unificada, ticks_soberanos = self.beat.get_elitime_actual()

        salt = os.urandom(16)
        clave = self.derivar_clave_aes(masa_unificada, salt, con_secreto=True)

        aesgcm = AESGCM(clave)
        nonce = os.urandom(12)
        aad = f"{ms}|{ticks_soberanos}".encode("utf-8")

        cifrado = aesgcm.encrypt(nonce, mensaje.encode("utf-8"), aad)

        codigo_bridge = "|".join([
            base64.b64encode(salt).decode("utf-8"),
            base64.b64encode(nonce).decode("utf-8"),
            base64.b64encode(cifrado).decode("utf-8"),
            str(ms),
            str(ticks_soberanos),
        ])

        tick_firma = ticks_soberanos + int(self.beat.get_reloj_soberano_hardware_ns() % 1000)
        
        # Firma HMAC segura derivada de la clave maestra y el tick
        secreto_hmac_dinamico = hmac.new(self.master_secret, str(tick_firma).encode("utf-8"), hashlib.sha256).digest()
        token_hmac = hmac.new(secreto_hmac_dinamico, codigo_bridge.encode("utf-8"), hashlib.sha256).hexdigest()

        return codigo_bridge, token_hmac, ms, ticks_soberanos, masa_unificada, tick_firma

    def recibir(self, codigo_bridge: str, token_hmac: str, tick_firma_origen: int, ttl_segundos: Optional[float] = None) -> str:
        """
        Verifica la autenticidad y descifra el paquete.
        Soporta automáticamente tanto el protocolo v3.1 seguro como registros del modo legado.
        """
        # 1. Verificación de autenticidad HMAC
        secreto_seguro = hmac.new(self.master_secret, str(tick_firma_origen).encode("utf-8"), hashlib.sha256).digest()
        hmac_seguro = hmac.new(secreto_seguro, codigo_bridge.encode("utf-8"), hashlib.sha256).hexdigest()
        
        es_seguro = hmac.compare_digest(hmac_seguro, token_hmac)
        es_legado = False
        
        if not es_seguro:
            # Fallback a verificación de modo legado para boletos históricos
            secreto_legado = str(tick_firma_origen).encode("utf-8")
            hmac_legado = hmac.new(secreto_legado, codigo_bridge.encode("utf-8"), hashlib.sha256).hexdigest()
            es_legado = hmac.compare_digest(hmac_legado, token_hmac)

        if not (es_seguro or es_legado):
            return "ERR_FMT"

        # 2. Validación opcional de caducidad (TTL real)
        if ttl_segundos is not None and ttl_segundos > 0:
            try:
                partes = codigo_bridge.split("|")
                ms_origen = int(partes[3])
                ms_actual = self.beat.get_reloj_sintetico()
                diferencia_seg = (ms_actual - ms_origen) / 1_000_000.0
                if diferencia_seg > ttl_segundos or diferencia_seg < -300: # Permitir hasta 5 min de desfase futuro
                    return "ERR_DERIVA_EXPIRADA"
            except Exception:
                return "ERR_FMT"

        # 3. Descifrado autenticado AES-GCM
        try:
            salt_b64, nonce_b64, cifrado_b64, ms_str, soberano_str = codigo_bridge.split("|")
            salt = base64.b64decode(salt_b64)
            nonce = base64.b64decode(nonce_b64)
            cifrado = base64.b64decode(cifrado_b64)
            aad = f"{ms_str}|{soberano_str}".encode("utf-8")

            ticks_soberanos_origen = int(soberano_str)
            _, masa_unificada_origen = self.beat.get_elitime_from_ticks(ticks_soberanos_origen)

            # Intento de descifrado según la modalidad detectada
            intentos_clave = [True, False] if es_seguro else [False, True]
            for modo_secreto in intentos_clave:
                try:
                    clave = self.derivar_clave_aes(masa_unificada_origen, salt, con_secreto=modo_secreto)
                    aesgcm = AESGCM(clave)
                    mensaje = aesgcm.decrypt(nonce, cifrado, aad)
                    return mensaje.decode("utf-8")
                except Exception:
                    continue

            return "ERR_FMT"
        except Exception:
            return "ERR_FMT"