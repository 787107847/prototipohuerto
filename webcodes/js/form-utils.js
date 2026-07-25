/* Utilidades compartidas de formularios */

// Patrón simple pero efectivo
const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function isValidEmail(value) {
	return EMAIL_REGEX.test(String(value).trim());
}

// Muestra u oculta el mensaje de error y resalta el campo
function setEmailError(input, errorMsg, show) {
	if (errorMsg) errorMsg.style.display = show ? "block" : "none";
	if (input) input.style.borderColor = show ? "#ff5555" : "";
}
