<?php

$Recaptcha = $_POST["g-recaptcha-response"];
$ClaveSecreta = "";
$response = file_get_contents("https://www.google.com/recaptcha/api/siteverify?secret=".$ClaveSecreta."&response=".$Recaptcha);

header('Content-Type: application/json');

if(!$Recaptcha){
    echo json_encode(["ok" => false, "msg" => "Error Captcha 1."]);
}else{
    $response = json_decode($response,true);
    if($response["success"]){
        if ($_SERVER["REQUEST_METHOD"] == "POST") {
            $nombre  = isset($_POST['name']) ? htmlspecialchars($_POST['name']) : '';
            $email   = isset($_POST['email']) ? htmlspecialchars($_POST['email']) : '';
            $mensaje = isset($_POST['message']) ? htmlspecialchars($_POST['message']) : '';

            $to = "**************";
            $subject = "Nuevo mensaje de contacto";
            $body = "Nombre: $nombre\nCorreo: $email\n\nMensaje:\n$mensaje";

            $headers  = "From: *************\r\n";
            $headers .= "Reply-To: $email\r\n";
            $headers .= "X-Mailer: PHP/" . phpversion();

            if (mail($to, $subject, $body, $headers)) {
                echo json_encode(["ok" => true, "msg" => "OK."]);
            } else {
                echo json_encode(["ok" => false, "msg" => "Error Email."]);
            }
            exit;
        }
    }else{
        echo json_encode(["ok" => false, "msg" => "Error Captcha."]);
    }
}
echo json_encode(["ok" => false, "msg" => "Método no permitido"]);
