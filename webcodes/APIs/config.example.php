<?php
// Copia este archivo como config.php y completa los valores reales.
// config.php está en .gitignore: NUNCA subas credenciales al repositorio.
// Alternativamente, define estos valores como variables de entorno del servidor.

return [
    // Base de datos
    'db_host' => getenv('DB_HOST') ?: 'localhost',
    'db_user' => getenv('DB_USER') ?: '',
    'db_pass' => getenv('DB_PASS') ?: '',
    'db_name' => getenv('DB_NAME') ?: '',

    // Clave compartida que deben enviar los dispositivos (cabecera X-Api-Key)
    // al insertar mediciones en test_data.php
    'api_key' => getenv('SENSOR_API_KEY') ?: '',

    // reCAPTCHA (clave secreta del servidor)
    'recaptcha_secret' => getenv('RECAPTCHA_SECRET') ?: '',

    // Formulario de contacto
    'contact_to'   => getenv('CONTACT_TO') ?: '',
    'contact_from' => getenv('CONTACT_FROM') ?: '',
];
