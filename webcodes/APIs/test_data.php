<?php 
//Reemplazar con los datos de tu BBBDD
$hostname = "*****";
$username = "****";
$password = "****";
$database = "****";

$conn = mysqli_connect($hostname, $username, $password, $database);

if (!$conn) {
    die("Connection failed: " . mysqli_connect_error());
}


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
