"""Demostración de CotizaFlow AI mediante la API REST."""

import os

import httpx
import streamlit as st

DEFAULT_API_URL = "http://127.0.0.1:8000"
PAGE_SIZE = 100


class ApiError(Exception):
    """Mensaje que la interfaz puede mostrar sin exponer detalles internos."""


def solicitar(client: httpx.Client, method: str, path: str, **kwargs):
    try:
        response = client.request(method, path, **kwargs)
    except (httpx.RequestError, httpx.InvalidURL) as error:
        if method == "POST":
            raise ApiError(
                "No se pudo confirmar el registro. Consulta los registros existentes "
                "antes de volver a enviarlo."
            ) from error
        raise ApiError(
            "No se pudo conectar con FastAPI. Comprueba que esté en ejecución."
        ) from error

    try:
        data = response.json()
    except ValueError:
        data = None

    if response.is_success and isinstance(data, dict):
        return data

    detail = data.get("detail") if isinstance(data, dict) else None
    if response.status_code == 422 and isinstance(detail, list):
        messages = []
        for item in detail:
            field = ".".join(str(part) for part in item["loc"][1:])
            message = item["msg"].removeprefix("Value error, ")
            messages.append(f"{field}: {message}" if field else message)
        raise ApiError("Revisa los datos ingresados. " + " · ".join(messages))

    if response.status_code in (404, 409) and isinstance(detail, dict):
        raise ApiError(detail["mensaje"])
    if response.status_code == 503:
        raise ApiError(
            "La base de datos no está disponible. Comprueba la inicialización y el estado de FastAPI."
        )
    if response.is_success:
        raise ApiError(
            "FastAPI devolvió una respuesta inesperada. Consulta los registros antes de reenviar."
        )
    raise ApiError(
        f"FastAPI no pudo completar la operación (HTTP {response.status_code})."
    )


def listar(client: httpx.Client, path: str, **filters) -> list:
    items = []
    while True:
        page = solicitar(
            client,
            "GET",
            path,
            params={"limit": PAGE_SIZE, "offset": len(items), **filters},
        )["items"]
        items.extend(page)
        if len(page) < PAGE_SIZE:
            return items


def soles(centavos: int) -> str:
    entero, fraccion = divmod(centavos, 100)
    return f"S/ {entero:,}.{fraccion:02d}"


def fecha(iso: str) -> str:
    return f"{iso[:10]} · {iso[11:16]} UTC"


def mostrar_catalogo(client: httpx.Client) -> None:
    st.header("Catálogo de productos")
    filtro = st.radio(
        "Disponibilidad", ["Todos", "Activos", "Inactivos"], horizontal=True
    )
    filtros = {} if filtro == "Todos" else {"activo": filtro == "Activos"}
    with st.spinner("Consultando catálogo…"):
        productos = listar(client, "/productos", **filtros)
    if not productos:
        st.info("No hay productos para este filtro.")
        return
    st.dataframe(
        [
            {
                "SKU": p["sku"],
                "Producto": p["nombre"],
                "Precio unitario": soles(p["precio_unitario_centavos"]),
                "Disponibilidad": "Activo" if p["activo"] else "Inactivo",
            }
            for p in productos
        ],
        hide_index=True,
        width="stretch",
    )


def mostrar_solicitudes(client: httpx.Client) -> None:
    st.header("Solicitudes comerciales")
    with st.form("registro_solicitud"):
        descripcion = st.text_area("Descripción de la solicitud", height=120)
        registrar = st.form_submit_button("Registrar solicitud", type="primary")
    if registrar:
        try:
            with st.spinner("Registrando solicitud…"):
                solicitud = solicitar(
                    client, "POST", "/solicitudes", json={"descripcion": descripcion}
                )
        except ApiError as error:
            st.error(str(error))
        else:
            st.session_state.ultima_solicitud = solicitud["id"]
            st.success(f"Solicitud #{solicitud['id']} registrada.")

    st.subheader("Solicitudes registradas")
    with st.spinner("Consultando solicitudes…"):
        solicitudes = listar(client, "/solicitudes")
    if not solicitudes:
        st.info("Todavía no hay solicitudes registradas.")
        return
    por_id = {s["id"]: s for s in solicitudes}
    seleccionado = st.selectbox(
        "Consultar solicitud",
        list(por_id),
        index=None,
        placeholder="Selecciona una solicitud",
        format_func=lambda id: f"#{id} · {fecha(por_id[id]['creada_en'])}",
    )
    if seleccionado is not None:
        st.text(por_id[seleccionado]["descripcion"])


def mostrar_detalle(detalle: dict, nombres: dict[int, str]) -> None:
    st.subheader(f"Cotización #{detalle['id']}")
    st.caption(
        f"Borrador · Solicitud #{detalle['solicitud_id']} · {fecha(detalle['creada_en'])}"
    )
    st.metric("Subtotal comercial · PEN", soles(detalle["subtotal_centavos"]))
    st.dataframe(
        [
            {
                "Producto": nombres.get(
                    linea["producto_id"], f"#{linea['producto_id']}"
                ),
                "Cantidad": linea["cantidad"],
                "Precio unitario aplicado": soles(linea["precio_unitario_centavos"]),
                "Subtotal de línea": soles(linea["subtotal_centavos"]),
            }
            for linea in detalle["lineas"]
        ],
        hide_index=True,
        width="stretch",
    )


def componer_borrador(
    client: httpx.Client, productos: list[dict], nombres: dict[int, str]
) -> None:
    if detalle := st.session_state.get("borrador_creado"):
        st.success(f"Borrador #{detalle['id']} guardado.")
        mostrar_detalle(detalle, nombres)
        st.divider()

    with st.spinner("Consultando solicitudes…"):
        solicitudes = listar(client, "/solicitudes")
    if not solicitudes:
        st.info(
            "Registra una solicitud en la sección Solicitudes para crear un borrador."
        )
        return
    por_id = {s["id"]: s for s in solicitudes}
    ultima = st.session_state.get("ultima_solicitud")
    ids = list(por_id)
    solicitud_id = st.selectbox(
        "Solicitud para cotizar",
        ids,
        index=ids.index(ultima) if ultima in por_id else None,
        placeholder="Selecciona una solicitud",
        format_func=lambda id: f"#{id} · {fecha(por_id[id]['creada_en'])}",
    )
    if solicitud_id is not None:
        st.text(por_id[solicitud_id]["descripcion"])

    lineas = st.session_state.setdefault("lineas_borrador", {})
    disponibles = {
        p["id"]: p for p in productos if p["activo"] and p["id"] not in lineas
    }
    st.subheader("Líneas del borrador")
    if disponibles:
        with st.form("agregar_linea"):
            producto_col, cantidad_col = st.columns([3, 1])
            producto_id = producto_col.selectbox(
                "Producto activo",
                list(disponibles),
                format_func=lambda id: f"{disponibles[id]['sku']} · {nombres[id]}",
            )
            cantidad = cantidad_col.number_input(
                "Cantidad", min_value=1, max_value=10_000, step=1
            )
            agregar = st.form_submit_button("Agregar línea")
        if agregar:
            lineas[producto_id] = cantidad
            st.rerun()
    else:
        st.info("No hay más productos activos disponibles para agregar.")

    for producto_id, cantidad in lineas.items():
        producto_col, cantidad_col, accion_col = st.columns([3, 1, 1])
        producto_col.text(nombres.get(producto_id, f"Producto #{producto_id}"))
        cantidad_col.text(f"{cantidad} ud.")
        if accion_col.button("Quitar", key=f"quitar_{producto_id}"):
            del lineas[producto_id]
            st.rerun()

    if st.button(
        "Generar borrador", type="primary", disabled=solicitud_id is None or not lineas
    ):
        payload = {
            "solicitud_id": solicitud_id,
            "lineas": [
                {"producto_id": producto_id, "cantidad": cantidad}
                for producto_id, cantidad in lineas.items()
            ],
        }
        try:
            with st.spinner("Guardando borrador…"):
                detalle = solicitar(client, "POST", "/cotizaciones", json=payload)
        except ApiError as error:
            st.error(str(error))
        else:
            st.session_state.borrador_creado = detalle
            lineas.clear()
            st.rerun()


def mostrar_cotizaciones(client: httpx.Client) -> None:
    st.header("Cotizaciones")
    vista = st.radio(
        "Vista de cotizaciones", ["Nuevo borrador", "Historial"], horizontal=True
    )
    with st.spinner("Consultando catálogo…"):
        productos = listar(client, "/productos")
    nombres = {p["id"]: p["nombre"] for p in productos}
    if vista == "Nuevo borrador":
        componer_borrador(client, productos, nombres)
        return
    with st.spinner("Consultando borradores…"):
        cotizaciones = listar(client, "/cotizaciones")
    if not cotizaciones:
        st.info("Todavía no hay borradores guardados.")
        return
    por_id = {c["id"]: c for c in cotizaciones}
    cotizacion_id = st.selectbox(
        "Borrador guardado",
        list(por_id),
        format_func=lambda id: f"#{id} · {soles(por_id[id]['subtotal_centavos'])}",
    )
    with st.spinner("Consultando detalle…"):
        detalle = solicitar(client, "GET", f"/cotizaciones/{cotizacion_id}")
    mostrar_detalle(detalle, nombres)


def main() -> None:
    st.set_page_config(page_title="CotizaFlow AI", page_icon="📋", layout="wide")
    st.html(
        '<div style="background:#11263b;color:#fff;padding:1.4rem 1.8rem;'
        'border-radius:0.85rem;margin-bottom:0.7rem;border-left:0.35rem solid #41c5a1">'
        '<h1 style="font-size:1.8rem;color:#fff;margin:0;padding:0">CotizaFlow AI</h1></div>'
    )
    secciones = {
        "Catálogo": mostrar_catalogo,
        "Solicitudes": mostrar_solicitudes,
        "Cotizaciones": mostrar_cotizaciones,
    }
    seccion = st.radio(
        "Navegación", list(secciones), horizontal=True, label_visibility="collapsed"
    )
    api_url = os.getenv("COTIZAFLOW_API_URL", DEFAULT_API_URL).strip()
    try:
        with httpx.Client(
            base_url=api_url, timeout=httpx.Timeout(10, connect=3)
        ) as client:
            secciones[seccion](client)
    except ApiError as error:
        st.error(str(error))
    except httpx.InvalidURL:
        st.error("COTIZAFLOW_API_URL no contiene una URL válida.")


if __name__ == "__main__":
    main()
