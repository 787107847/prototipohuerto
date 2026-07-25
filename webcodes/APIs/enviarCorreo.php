<?php
require_once __DIR__ . '/config_loader.php';

header('Content-Type: application/json');

if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    http_response_code(405);
    echo json_encode(["ok" => false, "msg" => "Método no permitido"]);
    exit;
}

$config = ecofloat_config();

$recaptcha = $_POST["g-recaptcha-response"] ?? '';
if ($recaptcha === '') {
    echo json_encode(["ok" => false, "msg" => "Error Captcha 1."]);
    exit;
}

$verify = @file_get_contents(
    "https://www.google.com/recaptcha/api/siteverify",
    false,
    stream_context_create([
        'http' => [
            'method'  => 'POST',
            'header'  => "Content-Type: application/x-www-form-urlencoded\r\n",
            'content' => http_build_query([
                'secret'   => $config['recaptcha_secret'],
                'response' => $recaptcha,
                'remoteip' => $_SERVER['REMOTE_ADDR'] ?? '',
            ]),
            'timeout' => 10,
        ],
    ])
);

$verified = json_decode((string) $verify, true);
if (!is_array($verified) || empty($verified["success"])) {
    echo json_encode(["ok" => false, "msg" => "Error Captcha."]);
    exit;
}

$nombre  = trim($_POST['name'] ?? '');
$email   = trim($_POST['email'] ?? '');
$mensaje = trim($_POST['message'] ?? '');

// Evita inyección de cabeceras: no se aceptan saltos de línea en los campos
// que terminan en cabeceras del correo.
$nombre = str_replace(["\r", "\n"], ' ', $nombre);

if ($nombre === '' || $mensaje === '' || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
    http_response_code(400);
    echo json_encode(["ok" => false, "msg" => "Datos del formulario inválidos."]);
    exit;
}

if (mb_strlen($nombre) > 100 || mb_strlen($email) > 254 || mb_strlen($mensaje) > 5000) {
    http_response_code(400);
    echo json_encode(["ok" => false, "msg" => "Datos del formulario demasiado largos."]);
    exit;
}

$to   = $config['contact_to'];
$from = $config['contact_from'];
if ($to === '' || $from === '') {
    error_log('Contacto: contact_to/contact_from no configurados.');
    http_response_code(500);
    echo json_encode(["ok" => false, "msg" => "Error Email."]);
    exit;
}

$subject = "Nuevo mensaje de contacto";
$body = "Nombre: $nombre\nCorreo: $email\n\nMensaje:\n$mensaje";

$headers  = "From: $from\r\n";
$headers .= "Reply-To: $email\r\n";
$headers .= "X-Mailer: PHP/" . phpversion();

if (mail($to, $subject, $body, $headers)) {
    echo json_encode(["ok" => true, "msg" => "OK."]);
} else {
    http_response_code(500);
    echo json_encode(["ok" => false, "msg" => "Error Email."]);
}
