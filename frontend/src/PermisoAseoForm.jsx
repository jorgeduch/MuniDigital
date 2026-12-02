import { useState } from "react";
import { validarRut } from "./validarRut.js";

// Formulario de solicitud de permiso de aseo.
// Seguridad (CWE-79): todo texto del usuario se muestra con renderizado JSX, que escapa
// automáticamente <, >, & y comillas. No se usa HTML crudo en ninguna parte de este archivo.
const VACIO = { nombre: "", rut: "", direccion: "", descripcion: "" };

export default function PermisoAseoForm({ onEnviar }) {
  const [valores, setValores] = useState(VACIO);
  const [errores, setErrores] = useState({});
  const [enviado, setEnviado] = useState(null);

  const cambiar = (campo) => (e) =>
    setValores((previos) => ({ ...previos, [campo]: e.target.value }));

  const enviar = (e) => {
    e.preventDefault();
    const limpio = Object.fromEntries(
      Object.entries(valores).map(([k, v]) => [k, v.trim()])
    );
    const nuevos = {};
    if (!limpio.nombre) nuevos.nombre = "Ingrese su nombre.";
    if (!validarRut(limpio.rut)) nuevos.rut = "RUT inválido.";
    if (!limpio.direccion) nuevos.direccion = "Ingrese su dirección.";
    if (!limpio.descripcion) nuevos.descripcion = "Describa su solicitud.";
    setErrores(nuevos);
    if (Object.keys(nuevos).length > 0) return;

    onEnviar?.(limpio);
    setEnviado(limpio);
    setValores(VACIO);
  };

  return (
    <form onSubmit={enviar} noValidate aria-label="Solicitud de permiso de aseo">
      <h2>Solicitud de permiso de aseo</h2>

      <label htmlFor="nombre">Nombre completo</label>
      <input id="nombre" value={valores.nombre} onChange={cambiar("nombre")} maxLength={150} />
      {errores.nombre && <p role="alert">{errores.nombre}</p>}

      <label htmlFor="rut">RUT</label>
      <input id="rut" value={valores.rut} onChange={cambiar("rut")} maxLength={12} />
      {errores.rut && <p role="alert">{errores.rut}</p>}

      <label htmlFor="direccion">Dirección</label>
      <input id="direccion" value={valores.direccion} onChange={cambiar("direccion")} maxLength={255} />
      {errores.direccion && <p role="alert">{errores.direccion}</p>}

      <label htmlFor="descripcion">Descripción de la solicitud</label>
      <textarea id="descripcion" value={valores.descripcion} onChange={cambiar("descripcion")} maxLength={500} />
      {errores.descripcion && <p role="alert">{errores.descripcion}</p>}

      <button type="submit">Enviar solicitud</button>

      {enviado && (
        <section aria-label="Resumen de la solicitud">
          <h3>Solicitud recibida</h3>
          <p>Nombre: {enviado.nombre}</p>
          <p>Dirección: {enviado.direccion}</p>
          <p>Descripción: {enviado.descripcion}</p>
        </section>
      )}
    </form>
  );
}
