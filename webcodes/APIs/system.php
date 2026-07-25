<?php
require_once __DIR__ . '/db.php';

$conn = db_connect();
db_use_chile_timezone($conn);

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
