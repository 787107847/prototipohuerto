<?php
require_once __DIR__ . '/db.php';

$conn = db_connect();


if (
    isset($_POST["temperatura"]) &&
    isset($_POST["humedad"]) &&
    isset($_POST["idSensor"])
) {

    $t = $_POST["temperatura"];
    $h = $_POST["humedad"];
    $idSensor = $_POST["idSensor"];

    $sql = "
        INSERT INTO medicion (Tiempo, Temperatura, Humedad, IdSensor)
        VALUES (CURRENT_TIMESTAMP, $t, $h, $idSensor)
    ";

    if (mysqli_query($conn, $sql)) {
        echo "Inserción correcta";
    } else {
        echo "Error: " . mysqli_error($conn);
    }
}
?>
