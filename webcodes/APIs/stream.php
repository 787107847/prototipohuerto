<?php
$frame = '/dev/shm/last_frame.jpg';

if (!file_exists($frame)) {
    http_response_code(404);
    exit;
}

if (!is_readable($frame)) {
    http_response_code(500);
    exit;
}

header('Content-Type: image/jpeg');

if (@readfile($frame) === false) {
    // La cabecera ya fue enviada; registrar y salir con error.
    error_log("stream.php: no se pudo leer $frame");
    http_response_code(500);
}
?>
