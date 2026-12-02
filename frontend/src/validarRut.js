// Misma regla que backend/validators.py: lista blanca + dígito verificador (módulo 11).
// Es solo una ayuda para el usuario; la validación que cuenta es la del servidor.
const RUT_RE = /^(\d{1,2})\.?(\d{3})\.?(\d{3})-?([\dkK])$/;

function digitoVerificador(cuerpo) {
  let suma = 0;
  let factor = 2;
  for (const digito of [...cuerpo].reverse()) {
    suma += Number(digito) * factor;
    factor = factor === 7 ? 2 : factor + 1;
  }
  const resto = 11 - (suma % 11);
  if (resto === 11) return "0";
  if (resto === 10) return "K";
  return String(resto);
}

export function validarRut(valor) {
  const m = RUT_RE.exec(valor);
  if (!m) return false;
  const cuerpo = m[1] + m[2] + m[3];
  return digitoVerificador(cuerpo) === m[4].toUpperCase();
}
