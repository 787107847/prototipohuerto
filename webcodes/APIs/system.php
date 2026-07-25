<?php
// Las credenciales se cargan desde config.php (no versionado) o variables de entorno.
require_once __DIR__ . '/config_loader.php';

$conn = ecofloat_db();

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

if ($result && mysqli_num_rows($result) > 0) {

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
            <td>' . htmlspecialchars((string) $row["IdSensor"], ENT_QUOTES, 'UTF-8') . '</td>
            <td>' . $interno . '</td>
            <td>' . htmlspecialchars((string) $row["IdBalsa"], ENT_QUOTES, 'UTF-8') . '</td>
            <td>' . htmlspecialchars($tiempo, ENT_QUOTES, 'UTF-8') . '</td>
            <td>' . htmlspecialchars((string) $temperatura, ENT_QUOTES, 'UTF-8') . ' °C</td>
            <td>' . htmlspecialchars((string) $humedad, ENT_QUOTES, 'UTF-8') . ' %</td>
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
