# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)
"""Doble del servicio SOAP de la AEAT.

Venia de `l10n_es_aeat_sii_oca/tests/test_sii_send_batch.py`, que es parte del
envio por lotes que la 19.0 de OCA introdujo y la 20.0 no trae. Se copia aqui
para no perder la cobertura de los contrastes.
"""

from zeep.exceptions import Fault


class FakeSiiService:
    """Stand-in for the AEAT SOAP service. It answers each record with the
    result configured for its number, "Correcto" by default, and rejects the
    whole request when it includes a faulty number, as the AEAT does with a
    schema error."""

    def __init__(self, results=None, faulty=()):
        self.results = results or {}
        self.faulty = faulty
        self.calls = []
        self.operations = []

    def SuministroLRFacturasEmitidas(self, header, payload):
        return self._answer("SuministroLRFacturasEmitidas", header, payload)

    def SuministroLRFacturasRecibidas(self, header, payload):
        return self._answer("SuministroLRFacturasRecibidas", header, payload)

    def AnulacionLRFacturasEmitidas(self, header, payload):
        return self._answer("AnulacionLRFacturasEmitidas", header, payload)

    def AnulacionLRFacturasRecibidas(self, header, payload):
        return self._answer("AnulacionLRFacturasRecibidas", header, payload)

    def _answer(self, operation, header, payload):
        if isinstance(payload, dict):  # zeep also accepts a single record
            payload = [payload]
        self.calls.append(payload)
        self.operations.append(operation)
        numbers = [inv["IDFactura"]["NumSerieFacturaEmisor"] for inv in payload]
        if set(numbers) & set(self.faulty):
            raise Fault("Codigo[4102].El XML no cumple el esquema.")
        lines = []
        for inv in payload:
            issuer = inv["IDFactura"]["IDEmisorFactura"].get("NIF")
            number = inv["IDFactura"]["NumSerieFacturaEmisor"]
            line = {
                "IDFactura": inv["IDFactura"],
                "EstadoRegistro": "Correcto",
                "CodigoErrorRegistro": None,
                "DescripcionErrorRegistro": None,
                "CSV": None,
                "RegistroDuplicado": None,
            }
            line.update(self.results.get((issuer, number), {}))
            lines.append(line)
        states = {line["EstadoRegistro"] for line in lines}
        if states == {"Correcto"}:
            state = "Correcto"
        elif states == {"Incorrecto"}:
            state = "Incorrecto"
        else:
            state = "ParcialmenteCorrecto"
        return {
            "CSV": False if state == "Incorrecto" else f"CSV{len(self.calls)}",
            "DatosPresentacion": None,
            "Cabecera": header,
            "EstadoEnvio": state,
            "RespuestaLinea": lines,
        }
