<?php
header('Content-Type: image/jpeg');
$frame = '/dev/shm/last_frame.jpg';

if (file_exists($frame)) {
    readfile($frame);
} else {
    http_response_code(404);
}
?>
