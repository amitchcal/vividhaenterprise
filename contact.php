<?php
// Vividha Enterprise enquiry handler for Hostinger: validates the form and emails info@vividhaenterprise.com.
header('Content-Type: application/json; charset=utf-8');
const TO = 'info@vividhaenterprise.com';
function out($code, $arr) { http_response_code($code); echo json_encode($arr); exit; }
if ($_SERVER['REQUEST_METHOD'] !== 'POST') out(405, ['success' => false]);
$d = json_decode(file_get_contents('php://input', false, null, 0, 20000), true) ?: [];
$one = function ($k, $max) use ($d) { return trim(mb_substr(str_replace(["\r", "\n"], ' ', (string)($d[$k] ?? '')), 0, $max)); };
$name = $one('name', 100); $email = $one('email', 180); $topic = $one('topic', 160);
$message = trim(mb_substr((string)($d['message'] ?? ''), 0, 3000));
if ($name === '' || $message === '' || !filter_var($email, FILTER_VALIDATE_EMAIL)) out(400, ['success' => false]);
$body = "Website enquiry\n\nName: $name\nEmail: $email\nTopic: $topic\n\n$message\n";
$headers = "From: Vividha Enterprise Website <" . TO . ">\r\nReply-To: $email\r\nContent-Type: text/plain; charset=utf-8";
$ok = mail(TO, '=?UTF-8?B?' . base64_encode("Website enquiry: $topic") . '?=', $body, $headers);
out($ok ? 200 : 500, ['success' => $ok]);
