"""Questions and requirements per procedure. REFERENTIAL demo data, not official."""


def question(key, text, *options):
    return {"key": key, "text": text, "options": [{"value": v, "label": l} for v, l in options]}


def requirement(name, description="", code=None, **conditions):
    return {"name": name, "description": description, "document_code": code,
            "accepts_upload": name not in IN_PERSON, "conditions": conditions}


# Not documents: shown at the counter, never uploaded.
IN_PERSON = {"Presencia del representante legal", "Casco certificado para la prueba práctica",
             "Pasaporte anterior"}

AGE = question("edad", "Edad del solicitante", ("mayor", "Mayor de edad"), ("menor", "Menor de edad"))
REQUEST = question("solicitud", "Tipo de solicitud", ("primera", "Primera vez"),
                   ("renovacion", "Renovación"), ("perdida", "Pérdida o robo"))
WHO = question("gestor", "Quién realiza la gestión", ("titular", "El titular"), ("apoderado", "Un apoderado"))

PROXY = [
    requirement("Poder notariado", "Que faculte al apoderado", gestor=["apoderado"]),
    requirement("Cédula del apoderado", "Original y copia", gestor=["apoderado"]),
]

RULES = {
    "cedula-identidad": ([AGE, REQUEST], [
        requirement("Partida de nacimiento", "Original y copia", "PARTIDA_NACIMIENTO", solicitud=["primera"]),
        requirement("Cédula de identidad anterior", "Si aún la conserva", "CEDULA", solicitud=["renovacion"]),
        requirement("Denuncia de pérdida o robo", solicitud=["perdida"]),
        requirement("Presencia del representante legal", edad=["menor"]),
        requirement("Cédula del representante", "Original y copia", edad=["menor"]),
    ]),
    "pasaporte": ([AGE, REQUEST], [
        requirement("Cédula de identidad vigente", code="CEDULA"),
        requirement("Comprobante de solicitud en línea"),
        requirement("Comprobante de pago del arancel"),
        requirement("Pasaporte anterior", "Entregar el original", solicitud=["renovacion"]),
        requirement("Denuncia de pérdida o robo", solicitud=["perdida"]),
        requirement("Partida de nacimiento del menor", code="PARTIDA_NACIMIENTO", edad=["menor"]),
        requirement("Autorización de ambos padres", edad=["menor"]),
    ]),
    "rif": ([
        question("persona", "Tipo de contribuyente", ("natural", "Persona natural"), ("juridica", "Persona jurídica")),
        question("solicitud", "Tipo de solicitud", ("primera", "Inscripción"), ("renovacion", "Actualización")),
        WHO,
    ], [
        requirement("Planilla de inscripción o actualización"),
        requirement("Cédula de identidad", "Del solicitante o representante legal", "CEDULA"),
        requirement("Comprobante de domicilio", "Recibo de servicio reciente"),
        requirement("RIF anterior", code="RIF", solicitud=["renovacion"]),
        requirement("Acta constitutiva registrada", persona=["juridica"]),
        *PROXY,
    ]),
    "licencia-conducir": ([
        REQUEST,
        question("vehiculo", "Tipo de vehículo", ("moto", "Motocicleta"), ("carro", "Automóvil")),
    ], [
        requirement("Cédula de identidad vigente", code="CEDULA"),
        requirement("Certificado médico vial vigente"),
        requirement("Comprobante de pago del arancel"),
        requirement("Constancia del curso de manejo", solicitud=["primera"]),
        requirement("Licencia anterior", solicitud=["renovacion"]),
        requirement("Denuncia de pérdida o robo", solicitud=["perdida"]),
        requirement("Casco certificado para la prueba práctica", solicitud=["primera"], vehiculo=["moto"]),
    ]),
    "registro-compania": ([
        question("socios", "Socios extranjeros", ("no", "No hay"), ("si", "Sí hay")),
        question("aporte", "Aporte del capital", ("efectivo", "En efectivo"), ("bienes", "En bienes")),
        WHO,
    ], [
        requirement("Reserva de nombre aprobada"),
        requirement("Acta constitutiva y estatutos", "Visados por abogado"),
        requirement("Cédulas de los socios", "Copia"),
        requirement("Comprobante de depósito bancario del capital", aporte=["efectivo"]),
        requirement("Inventario de bienes firmado por contador", aporte=["bienes"]),
        requirement("Pasaporte de los socios extranjeros", socios=["si"]),
        *PROXY,
    ]),
}
