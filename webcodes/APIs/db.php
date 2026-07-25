<?php
// Configuración y conexión compartida a la BBDD.
// Reemplazar con los datos de tu BBDD.
define('DB_HOSTNAME', '*****');
define('DB_USERNAME', '****');
define('DB_PASSWORD', '****');
define('DB_DATABASE', '****');

function db_connect()
{
    $conn = mysqli_connect(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);

    if (!$conn) {
        die("<p>Conexión fallida: " . mysqli_connect_error() . "</p>");
    }

    return $conn;
}

// Zona horaria Chile (maneja horario de verano automáticamente)
function db_use_chile_timezone($conn)
{
    mysqli_query($conn, "SET time_zone = '-03:00'");
    date_default_timezone_set('America/Santiago');
}
?>
