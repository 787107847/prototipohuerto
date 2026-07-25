<?php
// Carga la configuración desde config.php (no versionado) o, si no existe,
// desde config.example.php, que a su vez lee variables de entorno.
function ecofloat_config()
{
    static $config = null;
    if ($config === null) {
        $local = __DIR__ . '/config.php';
        $config = file_exists($local)
            ? require $local
            : require __DIR__ . '/config.example.php';
    }
    return $config;
}

function ecofloat_db()
{
    $c = ecofloat_config();
    $conn = @mysqli_connect($c['db_host'], $c['db_user'], $c['db_pass'], $c['db_name']);
    if (!$conn) {
        // No se expone el error real del motor al cliente.
        error_log('DB connection failed: ' . mysqli_connect_error());
        http_response_code(500);
        exit('Servicio no disponible.');
    }
    mysqli_set_charset($conn, 'utf8mb4');
    return $conn;
}
