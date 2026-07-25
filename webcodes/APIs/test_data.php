<?php
require_once __DIR__ . '/config_loader.php';

header('Content-Type: application/json');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(["ok" => false, "msg" => "Método no permitido"]);
    exit;
}

// Autenticación por clave compartida (cabecera X-Api-Key)
$config = ecofloat_config();
$apiKey = $_SERVER['HTTP_X_API_KEY'] ?? '';
if ($config['api_key'] === '' || !hash_equals($config['api_key'], $apiKey)) {
    http_response_code(401);
    echo json_encode(["ok" => false, "msg" => "No autorizado"]);
    exit;
}

$temperatura = filter_input(INPUT_POST, 'temperatura', FILTER_VALIDATE_FLOAT);
$humedad     = filter_input(INPUT_POST, 'humedad', FILTER_VALIDATE_FLOAT);
$idSensor    = filter_input(INPUT_POST, 'idSensor', FILTER_VALIDATE_INT);

if ($temperatura === false || $temperatura === null ||
    $humedad === false || $humedad === null ||
    $idSensor === false || $idSensor === null) {
    http_response_code(400);
    echo json_encode(["ok" => false, "msg" => "Parámetros inválidos"]);
    exit;
}

// Rangos plausibles para un DHT22
if ($temperatura < -40 || $temperatura > 80 ||
    $humedad < 0 || $humedad > 100 ||
    $idSensor < 1) {
    http_response_code(400);
    echo json_encode(["ok" => false, "msg" => "Valores fuera de rango"]);
    exit;
}

$conn = ecofloat_db();

$stmt = mysqli_prepare(
    $conn,
    "INSERT INTO medicion (Tiempo, Temperatura, Humedad, IdSensor)
     VALUES (CURRENT_TIMESTAMP, ?, ?, ?)"
);
mysqli_stmt_bind_param($stmt, "ddi", $temperatura, $humedad, $idSensor);

if (mysqli_stmt_execute($stmt)) {
    echo json_encode(["ok" => true, "msg" => "Inserción correcta"]);
} else {
    error_log('Insert failed: ' . mysqli_stmt_error($stmt));
    http_response_code(500);
    echo json_encode(["ok" => false, "msg" => "Error al guardar la medición"]);
}

mysqli_stmt_close($stmt);
mysqli_close($conn);
