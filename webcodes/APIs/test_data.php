<?php
//Reemplazar con los datos de tu BBBDD
$hostname = "*****";
$username = "****";
$password = "****";
$database = "****";

$conn = mysqli_connect($hostname, $username, $password, $database);

if (!$conn) {
    http_response_code(500);
    echo "Connection failed: " . mysqli_connect_error();
    exit;
}

if (
    !isset($_POST["temperatura"]) ||
    !isset($_POST["humedad"]) ||
    !isset($_POST["idSensor"])
) {
    http_response_code(400);
    echo "Error: faltan parámetros (temperatura, humedad, idSensor)";
    mysqli_close($conn);
    exit;
}

$t = $_POST["temperatura"];
$h = $_POST["humedad"];
$idSensor = $_POST["idSensor"];

$sql = "
    INSERT INTO medicion (Tiempo, Temperatura, Humedad, IdSensor)
    VALUES (CURRENT_TIMESTAMP, ?, ?, ?)
";

$stmt = mysqli_prepare($conn, $sql);

if ($stmt === false) {
    http_response_code(500);
    echo "Error: " . mysqli_error($conn);
    mysqli_close($conn);
    exit;
}

mysqli_stmt_bind_param($stmt, "ddi", $t, $h, $idSensor);

if (mysqli_stmt_execute($stmt)) {
    echo "Inserción correcta";
} else {
    http_response_code(500);
    echo "Error: " . mysqli_stmt_error($stmt);
}

mysqli_stmt_close($stmt);
mysqli_close($conn);
?>
