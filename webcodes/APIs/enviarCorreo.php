<?php

header('Content-Type: application/json');

// Devuelve una única respuesta JSON y termina la ejecución.
function responder($ok, $msg, $status = 200)
{
    http_response_code($status);
    echo json_encode(["ok" => $ok, "msg" => $msg]);
    exit;
}

if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    responder(false, "Método no permitido", 405);
}

$Recaptcha = isset($_POST["g-recaptcha-response"]) ? $_POST["g-recaptcha-response"] : "";

if (!$Recaptcha) {
    responder(false, "Error Captcha 1.", 400);
}

$ClaveSecreta = "";
$verifyUrl = "https://www.google.com/recaptcha/api/siteverify?secret=" . urlencode($ClaveSecreta) . "&response=" . urlencode($Recaptcha);
$response = @file_get_contents($verifyUrl);

// La verificación puede fallar por red/DNS; no lo tratamos como captcha válido.
if ($response === false) {
    responder(false, "No se pudo verificar el captcha. Intenta nuevamente.", 502);
}

$response = json_decode($response, true);

if (!is_array($response) || empty($response["success"])) {
    responder(false, "Error Captcha.", 400);
}

$nombre  = isset($_POST['name']) ? htmlspecialchars($_POST['name']) : '';
$email   = isset($_POST['email']) ? htmlspecialchars($_POST['email']) : '';
$mensaje = isset($_POST['message']) ? htmlspecialchars($_POST['message']) : '';

$to = "**************";
$subject = "Nuevo mensaje de contacto";
$body = "Nombre: $nombre\nCorreo: $email\n\nMensaje:\n$mensaje";

$headers  = "From: *************\r\n";
$headers .= "Reply-To: $email\r\n";
$headers .= "X-Mailer: PHP/" . phpversion();

if (mail($to, $subject, $body, $headers)) {
    responder(true, "OK.");
} else {
    responder(false, "Error Email.", 500);
}
