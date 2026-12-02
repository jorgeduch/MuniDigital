import { readFileSync } from "node:fs";
import { join } from "node:path";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import PermisoAseoForm from "./PermisoAseoForm.jsx";
import { validarRut } from "./validarRut.js";

const XSS = "<script>alert(1)</script><img src=x onerror=alert(2)>";

async function llenar(usuario, { nombre = "Ana", rut = "12345678-5", direccion = "Calle 1", descripcion = "Retiro de ramas" } = {}) {
  await usuario.type(screen.getByLabelText("Nombre completo"), nombre);
  await usuario.type(screen.getByLabelText("RUT"), rut);
  await usuario.type(screen.getByLabelText("Dirección"), direccion);
  await usuario.type(screen.getByLabelText("Descripción de la solicitud"), descripcion, { delay: null });
  await usuario.click(screen.getByRole("button", { name: "Enviar solicitud" }));
}

describe("validarRut", () => {
  it.each(["12345678-5", "12.345.678-5", "10000013-K", "10000013-k"])("acepta %s", (rut) => {
    expect(validarRut(rut)).toBe(true);
  });
  it.each(["12345678-4", "' OR 1=1 --", "12345678-5\n", "", "abc"])("rechaza %j", (rut) => {
    expect(validarRut(rut)).toBe(false);
  });
});

describe("PermisoAseoForm", () => {
  it("muestra texto con etiquetas HTML como texto, sin crear elementos (CWE-79)", async () => {
    const usuario = userEvent.setup();
    const { container } = render(<PermisoAseoForm />);
    await llenar(usuario, { descripcion: XSS });
    expect(screen.getByText(`Descripción: ${XSS}`)).toBeInTheDocument();
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("img")).toBeNull();
  });

  it("no usa HTML crudo en el código fuente", () => {
    const fuente = readFileSync(join(process.cwd(), "src", "PermisoAseoForm.jsx"), "utf8");
    const prohibido = ["dangerously" + "SetInnerHTML", "inner" + "HTML", "eval("];
    for (const p of prohibido) expect(fuente).not.toContain(p);
  });

  it("rechaza un RUT inválido y no envía", async () => {
    const usuario = userEvent.setup();
    const onEnviar = vi.fn();
    render(<PermisoAseoForm onEnviar={onEnviar} />);
    await llenar(usuario, { rut: "12345678-4" });
    expect(screen.getByRole("alert")).toHaveTextContent("RUT inválido.");
    expect(onEnviar).not.toHaveBeenCalled();
  });

  it("exige todos los campos", async () => {
    const usuario = userEvent.setup();
    const onEnviar = vi.fn();
    render(<PermisoAseoForm onEnviar={onEnviar} />);
    await usuario.click(screen.getByRole("button", { name: "Enviar solicitud" }));
    expect(screen.getAllByRole("alert")).toHaveLength(4);
    expect(onEnviar).not.toHaveBeenCalled();
  });

  it("envía datos válidos sin espacios sobrantes", async () => {
    const usuario = userEvent.setup();
    const onEnviar = vi.fn();
    render(<PermisoAseoForm onEnviar={onEnviar} />);
    await llenar(usuario, { nombre: "  Ana  " });
    expect(onEnviar).toHaveBeenCalledTimes(1);
    expect(onEnviar.mock.calls[0][0].nombre).toBe("Ana");
  });
});
