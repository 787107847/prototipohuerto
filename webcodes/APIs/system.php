<?php
//Reemplazar con los datos de tu BBBDD
$hostname = "*****";
$username = "****";
$password = "****";
$database = "****";
$conn = mysqli_connect($hostname, $username, $password, $database);

if (!$conn) {
    die("<p>Conexión fallida: " . mysqli_connect_error() . "</p>");
}

mysqli_query($conn, "SET time_zone = '-03:00'");


// Zona horaria Chile (maneja horario de verano automáticamente)
date_default_timezone_set('America/Santiago');

$sql = "
SELECT 
    m.Tiempo,
    m.Temperatura,
    m.Humedad,
    s.IdSensor,
    s.EsInterno,
    s.IdBalsa
FROM medicion m
JOIN sensor s ON m.IdSensor = s.IdSensor
ORDER BY m.Tiempo DESC
LIMIT 6
";

$result = mysqli_query($conn, $sql);

if ($result === false) {
    http_response_code(500);
    echo "<p>Error al consultar las mediciones: " . htmlspecialchars(mysqli_error($conn)) . "</p>";
    mysqli_close($conn);
    exit;
}

if (mysqli_num_rows($result) > 0) {

    echo '
<div class="table-responsive-sm">
<table class="table table-striped table-hover">
    <thead>
        <tr>
            <th><i class="fa-solid fa-microchip"></i> Sensor</th>
            <th><i class="fa-solid fa-house"></i> Ubicación</th>
            <th><i class="fa-solid fa-water"></i> Balsa</th>
            <th><i class="fa-solid fa-clock"></i> Tiempo</th>
            <th><i class="fa-solid fa-thermometer-half"></i> Temp (°C)</th>
            <th><i class="fa-solid fa-droplet"></i> Humedad (%)</th>
        </tr>
    </thead>
    <tbody>
';

    while ($row = mysqli_fetch_assoc($result)) {

        // Formateos
        $tiempo = date("d-m-Y H:i", strtotime($row["Tiempo"]));
        $temperatura = ceil($row["Temperatura"]);
        $humedad = number_format($row["Humedad"], 1);

        $interno = $row["EsInterno"]
            ? '<span class="badge bg-success">Interno</span>'
            : '<span class="badge bg-warning text-dark">Externo</span>';

        echo '
        <tr>
            <td>' . $row["IdSensor"] . '</td>
            <td>' . $interno . '</td>
            <td>' . $row["IdBalsa"] . '</td>
            <td>' . $tiempo . '</td>
            <td>' . $temperatura . ' °C</td>
            <td>' . $humedad . ' %</td>
        </tr>
        ';
    }

    echo '
    </tbody>
</table>
</div>
';

} else {
    echo "<p>No hay mediciones disponibles.</p>";
}

mysqli_close($conn);
?>
